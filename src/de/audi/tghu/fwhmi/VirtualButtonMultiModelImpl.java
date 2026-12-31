package de.audi.tghu.fwhmi;

import de.audi.atip.hmi.event.JoystickEvent;
import de.audi.atip.hmi.event.KeyEvent;
import de.audi.atip.hmi.event.KeyListener;
import de.audi.atip.hmi.event.ModelUpdateEvent;
import de.audi.atip.hmi.event.WheelButtonEvent;
import de.audi.atip.hmi.modelaccess.ButtonModelGUI;
import de.audi.atip.hmi.modelaccess.ChoiceModelGUI;
import de.audi.atip.hmi.modelaccess.HMIModelGUI;
import de.audi.atip.hmi.modelaccess.RangeModelGUI;
import de.audi.atip.hmi.view.Screen;
import de.audi.atip.timer.Timer;
import de.audi.atip.timer.TimerListener;
import de.audi.tghu.combi.ddp2.CombiFrameStatusHandler;
import java.util.Vector;

/**
 * Takes the place of Audi's small class with this name, which passes the keys
 * that work on every screen to radio, media and navigation. Every key does what it did, except the * key (JOKER1):
 * that one goes round the Drive Select modes. A press only moves the choice and shows it in the cluster; one second
 * after the last press the car gets one request, with the same call as a choice in the Drive Select menu.
 * Nothing is sent to the car by us: Audi's CharismaProcessor does that, or refuses. Any doubt: do nothing.
 */
public class VirtualButtonMultiModelImpl implements KeyListener, VirtualButtonMultiModel, TimerListener, Runnable {
    private static final int STAR = 50;           // KeyEvent.KEY_JOKER1
    private static final int MODE = @MODE@;        // the choice in the Drive Select menu
    private static final int ALLOWED = @ALLOWED@;     // 0 = the menu may change the mode now
    private static final int FREE = 0;
    private static final long WAIT = 1000, TOO_LATE = 3000;   // ms after the last press; later than that: do nothing
    private static final long ANSWER = 3000;      // ms that the car gets to answer
    // The round: individual, comfort, dynamic. From any other mode the first press gives individual.
    // The numbers: 2 efficiency, 3 comfort, 4 auto, 5 dynamic, 6 race, 7 individual. AVAILABLE goes with ITEM.
    private static final int[] ITEM = {7, 3, 5};
    private static final int[] AVAILABLE = {@INDIVIDUAL@, @COMFORT@, @DYNAMIC@};
    private static final String[] NAME = {"Individual", "Comfort", "Dynamic"};
    private static final String TITLE = "Audi Drive Select", REFUSED = "Not changed";

    protected HMIModelGUI model;
    protected Vector models = new Vector();
    protected int id;
    protected int keyCode;

    public VirtualButtonMultiModelImpl(int id) { this.id = id; }
    public VirtualButtonMultiModelImpl(int id, int keyCode) { this.id = id; this.keyCode = keyCode; }

    /** So that a test program can see that this class is used, and not Audi's. */
    public String toString() { return "star key 1"; }

    public int getModelID() { return id; }
    public void setModel(HMIModelGUI m) { model = (ButtonModelGUI) m; }
    public void addModel(ButtonModelGUI m) { models.add(m); }
    public void disconnecting() { }
    public void connected(Screen screen, boolean b) { }
    public void setStatus(int status) { }
    public void notifyChange(int a, int b) { }
    public void keyMoved(JoystickEvent e) { }
    public void processModelUpdateEvent(ModelUpdateEvent e) { }

    public void keyPressed(KeyEvent e) {
        int key = e.getKeyCode(), terminal = e.getTerminalID();
        if (key == STAR) {
            try { choose(terminal); } catch (Throwable ignored) { }   // never disturb the menus
            return;
        }
        if (model != null) press((ButtonModelGUI) model, key, terminal);
        for (int i = 0, n = models.size(); i < n; i++) press((ButtonModelGUI) models.get(i), key, terminal);
    }

    private static void press(ButtonModelGUI m, int key, int terminal) {
        m.keyPressed(key, terminal);
        m.keyTyped(key, terminal);
    }

    public void keyReleased(KeyEvent e) {
        int key = e.getKeyCode(), terminal = e.getTerminalID();
        if (key == STAR) return;
        if (model != null) ((ButtonModelGUI) model).keyReleased(key, terminal);
        for (int i = 0, n = models.size(); i < n; i++) ((ButtonModelGUI) models.get(i)).keyReleased(key, terminal);
    }

    public void keyTurned(WheelButtonEvent e) {
        if (!(model instanceof RangeModelGUI)) return;
        RangeModelGUI range = (RangeModelGUI) model;
        if (e.getDirection() == 1) range.decrement(e.getClickCount(), e.getTerminalID());
        else range.increment(e.getClickCount(), e.getTerminalID());
    }

    private static ChoiceModelGUI choice(int model) {
        return (ChoiceModelGUI) FwHMI.getHMIServiceImpl().getModel(model);
    }

    // --- the * key. Everything below runs on the thread of Audi's menus, except fireTimer.

    private Timer timer, check;
    private int chosen = -1;      // place in ITEM, waiting for the timer; -1 = nothing
    private int from;             // the mode when choosing started
    private int sent = -1;        // place in ITEM that the car was asked for, until it answers; -1 = nothing
    private int sentFrom;         // what the menu showed at that moment
    private int terminal;
    private long pressedAt;

    /** The mode, or the one the car was just asked for: the menu only follows when the car has answered. */
    private int current() {
        int shown = choice(MODE).getValue();
        if (sent >= 0) {
            if (shown == sentFrom) return ITEM[sent];
            sent = -1;                            // answered, or changed elsewhere
        }
        return shown;
    }

    /** A press only moves the choice and shows it. */
    private void choose(int terminal) {
        if (choice(ALLOWED).getValue() != FREE) return;
        int value = current(), now = -1;
        if (value < 2 || value > 7) return;       // the MMI does not know the mode yet
        if (chosen < 0 || value != from) {
            from = value;
            for (int i = 0; i < ITEM.length; i++) if (ITEM[i] == value) now = i;
        } else {
            now = chosen;
        }
        int last = now < 0 ? value : ITEM[now];
        for (int step = 1; step <= ITEM.length; step++) {
            int i = (now + step) % ITEM.length;
            if (ITEM[i] != last && choice(AVAILABLE[i]).getValue() == FREE) {
                chosen = i;
                this.terminal = terminal;
                pressedAt = System.currentTimeMillis();
                if (timer == null) timer = new Timer("starkey", WAIT, true, this);
                timer.restart();
                show(NAME[i]);
                return;
            }
        }
    }

    /** On Audi's timer thread: pass it on to the thread of the menus, as Audi does for its popups. */
    public void fireTimer(Timer t) { EventQueue.invokeLater(this); }
    public void cancelTimer(Timer t) { }

    public void run() {
        try {
            if (chosen >= 0 && !timer.isRunning()) send();
            if (sent >= 0 && !check.isRunning() && current() != choice(MODE).getValue()) {   // no answer from the car
                sent = chosen = -1;
                show(REFUSED);
            }
        } catch (Throwable ignored) { }           // never disturb the menus
    }

    /** WAIT after the last press: one request, for the mode where the choice ended. */
    private void send() {
        int i = chosen;
        chosen = -1;
        if (current() != from || ITEM[i] == from) return;         // changed elsewhere, or back where it was
        long waited = System.currentTimeMillis() - pressedAt;
        if (waited < 0 || waited > TOO_LATE || choice(ALLOWED).getValue() != FREE || choice(AVAILABLE[i]).getValue() != FREE) {
            show(REFUSED);
            return;
        }
        ChoiceModelGUI mode = choice(MODE);
        int shown = mode.getValue();
        try {
            mode.itemSelected(ITEM[i], terminal);
        } catch (Throwable error) {
            show(REFUSED);
            return;
        }
        sentFrom = shown;
        sent = i;
        if (check == null) check = new Timer("starkeycheck", ANSWER, true, this);
        check.restart();
    }

    /** Audi's own short message in the cluster; Audi's timer takes it away again. Some clusters leave out the title. */
    private static void show(String text) {
        CombiFrameStatusHandler.getInstance().showMMIHintFrame(TITLE, TITLE + "\n" + text);
    }
}
