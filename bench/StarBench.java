import de.audi.atip.hmi.HMIApplication;
import de.audi.atip.hmi.event.KeyEvent;
import de.audi.atip.hmi.model.HMIModel;
import de.audi.atip.hmi.modelaccess.*;
import de.audi.atip.log.LogChannel;
import de.audi.tghu.car.app.*;
import de.audi.tghu.fwhmi.*;
import java.io.*;
import de.audi.tghu.combi.ddp2.*;
import de.audi.tghu.combi.ddp2.diag.CombiLogger;
import de.audi.tghu.combi.ddp2.dsi.CombiDSIConnector;
import java.lang.reflect.*;
import org.dsi.ifc.datadisplayddp2.*;
import org.dsi.ifc.carsuspensioncontrolext.*;

/**
 * Audi's own key class and Drive Select code, with a simulated car behind it. One command per line:
 *   press [KEY]        press and release a key (50 = the * key)
 *   mode N / state N   the car reports mode N (1 dynamic 2 auto 3 comfort 4 individual 6 efficiency 7 race) /
 *                      whether the mode may change (2 = yes)
 *   have LETTERS       modes the car has: d a c i e r
 *   dead on|off        the car's interface gives an error       silent on|off   the car never answers
 *   late MS            the car answers after MS (300 at the start). In the car the menu's choice only changes with that
 *                      answer; the first bench changed it at once and so missed a mistake (seen in the car)
 *   cluster on|off     the cluster is awake / asleep       wait MS   time goes by
 *   refuse             Audi's code does not let our header row in between
 *   header             start the letter        nav TEXT | phone TEXT   Audi writes that cell of the header row
 *   car                Audi's setDSI as in the car, and a second key gets connected: the letter starts by itself
 *   noqueue | queue    the menus' queue gives an error / works again       lose MS   busy, and what came in that queue is lost
 *   rounds N           N rounds of the header row, one second apart, without waiting: "ROUNDS grown KB, queue length"
 *   fail               the next text for the cluster gives an error
 *   callstate N        Audi hears from the phone: 1 none, 2 dialling, 3 active, ... Sent on only if the cluster has shown the phone page
 *   rgstate N          the same for a route: above 1 = being calculated or active (only Audi's own record of it)
 *   busy MS            time goes by, but the thread of the menus is busy: "WAITING n" events in its queue
 * Answers: "HEAD ..." a cell of the header row, "DASH ..." what the cluster was sent, "KEY ..." what radio, media and navigation got, "CAR ..." what the car was asked, "MODE n" the menu's choice.
 */
public final class StarBench {
    static PrintStream out;
    static CharismaProcessor drive;
    static boolean dead, silent, refuse, broken, fail;
    static java.util.ArrayList waiting;
    static long late = 300;
    static java.util.ArrayList<long[]> answers = new java.util.ArrayList<long[]>();   // when, mode
    static EventQueue events;
    static CombiCommandQueue queue;

    /** Everything that is due now: the car's answers, the menu thread's events, messages to the cluster. */
    static void work() {
        if (broken) return;
        while (!answers.isEmpty() && answers.get(0)[0] <= System.currentTimeMillis())
            drive.updateCharismaActiveProfile((int) answers.remove(0)[1], 1);
        while (events.getQueueLength() > 0) events.getNextEvent().dispatch();
        for (int i = 0; i < 50 && queue.getSize() > 0 && !queue.isDSIBufferFull(); i++) queue.executeNextCommand();
    }

    static Field field(Class<?> c, String name) throws Exception { Field f = c.getDeclaredField(name); f.setAccessible(true); return f; }
    static Object make(Class<?> c) throws Exception {
        Field f = field(Class.forName("sun.misc.Unsafe"), "theUnsafe");
        return ((sun.misc.Unsafe) f.get(null)).allocateInstance(c);
    }
    static Object zero(Class<?> t) {
        return t == boolean.class ? (Object) false : t == int.class ? (Object) 0 : t == long.class ? (Object) 0L : t == short.class ? (Object) (short) 0 : null;
    }
    static long used() {
        for (int i = 0; i < 3; i++) System.gc();
        return Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory();
    }
    static Object quiet(Class<?> type) {
        return Proxy.newProxyInstance(StarBench.class.getClassLoader(), new Class<?>[]{type}, new InvocationHandler() {
            public Object invoke(Object p, Method m, Object[] a) { return zero(m.getReturnType()); }});
    }

    public static void main(String[] args) {
        try { run(); } catch (Throwable t) { t.printStackTrace(); }
        System.exit(1);                           // Audi's timers would keep Java running
    }

    static void run() throws Exception {
        out = System.out;
        System.setOut(System.err);
        final CarModelBank bank = new CarModelBank();
        // the menu program, only as far as looking up a model
        FwHMI hmi = (FwHMI) make(FwHMI.class);
        field(FwHMI.class, "p").set(null, hmi);
        field(FwHMI.class, "e").set(null, hmi);
        HMIApplication[] apps = new HMIApplication[10];
        apps[6] = (HMIApplication) Proxy.newProxyInstance(StarBench.class.getClassLoader(), new Class<?>[]{HMIApplication.class}, new InvocationHandler() {
            public Object invoke(Object p, Method m, Object[] a) {
                return m.getName().equals("getModel") ? bank.getModel((Integer) a[a.length - 1]) : zero(m.getReturnType());
            }});
        field(FwHMI.class, "D").set(hmi, apps);

        CarMenus menus = (CarMenus) make(CarMenus.class);
        LogChannel log = (LogChannel) quiet(LogChannel.class);
        field(CarMenus.class, "a").set(menus, log);
        field(CarMenus.class, "m").set(menus, log);
        field(CarMenus.class, "p").set(menus, bank);
        field(CarMenus.class, "ag").setInt(menus, 31);
        field(CarMenus.class, "w").set(menus, Proxy.newProxyInstance(StarBench.class.getClassLoader(),
                new Class<?>[]{DSICarSuspensionControlExt.class}, new InvocationHandler() {
            public Object invoke(Object p, Method m, Object[] a) {
                if (!m.getName().startsWith("set") || m.getName().startsWith("setNot")) return zero(m.getReturnType());
                out.println("CAR " + m.getName() + " " + (a == null ? "" : a[0]));
                if (dead) throw new IllegalStateException("error");
                if (!silent && m.getName().equals("setCharismaActiveProfile"))
                    answers.add(new long[]{System.currentTimeMillis() + late, (Integer) a[0]});
                return null;
            }}));
        field(CharismaProcessor.class, "a").setBoolean(null, false);   // CarMenus sets this: true only without a car
        field(CarStorage.class, "j").set(null, menus);
        // without its constructor, which needs the whole car menu: only what choosing a mode uses
        drive = (CharismaProcessor) make(CharismaProcessor.class);
        field(CharismaProcessor.class, "b").set(drive, menus);
        field(CharismaProcessor.class, "l").set(drive, new boolean[8]);
        field(CharismaProcessor.class, "M").set(drive, new CharismaProfilesModification());
        ViewOption none = new ViewOption(0, 0);
        field(CharismaProcessor.class, "G").set(drive, new CharismaViewOptions(none, none, none, none, none, none, none, none, none, none, none));
        ((ChoiceModelApp) bank.getModel(@MODE@)).setChoiceListener(drive);

        CombiLogger.getTestInstance();
        CombiDSIConnector.getInstance().setDSI((DSIDataDisplayDDP2) Proxy.newProxyInstance(StarBench.class.getClassLoader(),
                new Class<?>[]{DSIDataDisplayDDP2.class}, new InvocationHandler() {
            public Object invoke(Object p, Method m, Object[] a) throws Throwable {
                if (m.getName().equals("setText") && fail) {
                    fail = false;
                    throw new org.dsi.ifc.base.DSINonFatalException("bench");
                }
                if (m.getName().equals("setText"))
                    out.println(((Short) a[0]).intValue() == 4 ? "HEAD " + a[1] + " " + a[2] : "DASH text " + a[0] + " " + a[1] + " " + a[2]);
                if (m.getName().equals("setFrameStatus"))
                    for (CFrameRequest f : ((CDisplayRequest) a[0]).getFrameRequest()) out.println("DASH frame " + f.frameID + " " + f.request);
                return m.getName().equals("getName") ? "bench" : zero(m.getReturnType());
            }}));
        queue = CombiCommandQueue.getInstance();

        // Audi's queue of the menu thread; here its events run after each command, on this one thread
        events = (EventQueue) make(EventQueue.class);
        field(EventQueue.class, "queue").set(events, new java.util.ArrayList());
        field(EventQueue.class, "logChannelEventQueue").set(events, log);
        field(EventQueue.class, "instance").set(null, events);

        VirtualButtonMultiModelImpl star = new VirtualButtonMultiModelImpl(15, 50);
        star.addModel((ButtonModelGUI) Proxy.newProxyInstance(StarBench.class.getClassLoader(), new Class<?>[]{ButtonModelGUI.class}, new InvocationHandler() {
            public Object invoke(Object p, Method m, Object[] a) {
                if (m.getName().startsWith("key")) out.println("KEY " + m.getName() + " " + a[0]);
                return zero(m.getReturnType());
            }}));
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in));
        for (String line; (line = in.readLine()) != null; ) {
            String[] w = line.trim().split(" ");
            if (w[0].equals("press")) {
                int key = w.length > 1 ? Integer.parseInt(w[1]) : 50;
                star.keyPressed(new KeyEvent(null, 10401, key, 0));
                star.keyReleased(new KeyEvent(null, 10402, key, 0));
            } else if (w[0].equals("mode")) drive.updateCharismaActiveProfile(Integer.parseInt(w[1]), 1);
            else if (w[0].equals("state")) {
                ViewOption[] v = new ViewOption[11];
                for (int i = 0; i < 11; i++) v[i] = new ViewOption(i == 9 ? Integer.parseInt(w[1]) : 2, 0);
                drive.updateCharismaViewOptions(new CharismaViewOptions(v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], v[9], v[10]), 1);
            } else if (w[0].equals("have")) {
                String h = w[1];
                Method set = CharismaProcessor.class.getDeclaredMethod("a", CharismaProfiles.class);
                set.setAccessible(true);
                set.invoke(drive, new CharismaProfiles(h.indexOf('d') >= 0, h.indexOf('a') >= 0, h.indexOf('c') >= 0, h.indexOf('i') >= 0, false, h.indexOf('e') >= 0, h.indexOf('r') >= 0));
                drive.updateCharismaProfilesModification(new CharismaProfilesModification(), 1);
            } else if (w[0].equals("dead")) dead = w[1].equals("on");
            else if (w[0].equals("cluster")) {
                if (w[1].equals("on")) CombiDriver.getInstance().powerStateChangedToOn();
                else CombiDriver.getInstance().powerStateChangedToOff();
            } else if (w[0].equals("silent")) silent = w[1].equals("on");
            else if (w[0].equals("late")) late = Integer.parseInt(w[1]);
            else if (w[0].equals("refuse")) refuse = true;
            else if (w[0].equals("header")) {
                // off the car Audi's setDSI refuses a second display; as in the car it takes one
                if (!refuse) System.setProperty("os.name", "QNX");
                field(stardrive.HeaderRow.class, "running").set(null, null);      // the one that the key class started is not due yet
                stardrive.HeaderRow.start(1000);
            }
            else if (w[0].equals("nav") || w[0].equals("phone"))
                CombiDSIConnector.getInstance().updateText((short) 4, (short) (w[0].equals("nav") ? 2 : 1), w[1], (short) 0, true);
            else if (w[0].equals("car")) {
                System.setProperty("os.name", "QNX");
                new VirtualButtonMultiModelImpl(16, 58).addModel((ButtonModelGUI) quiet(ButtonModelGUI.class));
            } else if (w[0].equals("noqueue")) {
                waiting = (java.util.ArrayList) field(EventQueue.class, "queue").get(events);
                field(EventQueue.class, "queue").set(events, null);
                broken = true;
            } else if (w[0].equals("queue")) {
                field(EventQueue.class, "queue").set(events, waiting);
                broken = false;
            } else if (w[0].equals("lose")) {
                Thread.sleep(Integer.parseInt(w[1]));
                ((java.util.ArrayList) field(EventQueue.class, "queue").get(events)).clear();
            }
            else if (w[0].equals("rounds")) {
                Object row = field(stardrive.HeaderRow.class, "running").get(null);
                Method round = stardrive.HeaderRow.class.getDeclaredMethod("round", long.class);
                round.setAccessible(true);
                long now = System.currentTimeMillis(), before = 0;
                int n = Integer.parseInt(w[1]);
                for (int i = 0; i < n; i++) {
                    if (i == n / 10) before = used();             // everything is loaded by then
                    round.invoke(row, now += 1000);
                }
                out.println("ROUNDS " + (used() - before) / 1024 + " " + (events.getQueueLength() + queue.getSize()));
            }
            else if (w[0].equals("fail")) fail = true;
            else if (w[0].equals("callstate"))
                de.audi.tghu.combi.ddp2.fw.CombiAppConnector.getInstance().updateCallStatus(Integer.parseInt(w[1]), 1, null);
            else if (w[0].equals("rgstate"))
                new de.audi.tghu.combi.ddp2.commandpool.CommandTypeApplicationStatusUpdate().setRGState(Short.parseShort(w[1]));
            else if (w[0].equals("busy")) {
                Thread.sleep(Integer.parseInt(w[1]));
                if (!broken) out.println("WAITING " + events.getQueueLength());
            }
            else if (w[0].equals("wait"))
                for (long end = System.currentTimeMillis() + Integer.parseInt(w[1]); System.currentTimeMillis() < end; Thread.sleep(10)) work();
            work();
            out.println("MODE " + ((ChoiceModelApp) bank.getModel(@MODE@)).getValue() + " allowed " + ((ChoiceModelApp) bank.getModel(@ALLOWED@)).getValue());
            out.println("END");
            out.flush();
        }
        System.exit(0);
    }
}
