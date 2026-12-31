package stardrive;

import de.audi.atip.hmi.modelaccess.ChoiceModelGUI;
import de.audi.atip.timer.Timer;
import de.audi.atip.timer.TimerListener;
import de.audi.tghu.combi.ddp2.CombiDriver;
import de.audi.tghu.combi.ddp2.CombiFrameStatusHandler;
import de.audi.tghu.fwhmi.EventQueue;
import de.audi.tghu.fwhmi.FwHMI;

/**
 * Twice per second, on the thread of Audi's menus: did the Drive Select mode change, by whatever button or menu? Then its
 * name shows briefly in the cluster, as Audi's own short message, the same call as the * key makes. The header row stays Audi's.
 * Only reads the mode. Only in the jar when it is built with --message.
 */
public final class ModeMessage implements TimerListener, Runnable {
    private static final int MODE = @MODE@;        // the choice in the Drive Select menu; follows the car. 6 is race: no message, never tried
    private static final String[] NAME = {null, null, "Efficiency", "Comfort", "Auto", "Dynamic", null, "Individual"};
    private static final String TITLE = "Audi Drive Select";
    private static final long PAUSE = 500;
    private static final long FIRST = 20000;      // after the keys are connected, so the menus can start first
    private static final long LOST = 10000;       // a round that did not come by then never comes
    private static ModeMessage running;

    private final Timer timer;
    private boolean asked;                        // a round waits in the queue of the menus
    private long askedAt;
    private int last = -1;                        // the last mode the MMI knew; -1 = none yet

    private ModeMessage() { timer = new Timer("stardrivemessage", FIRST, true, this); }

    /** For the key class, when Audi connects the keys. A second call does nothing. */
    public static synchronized void start() {
        if (running != null) return;
        ModeMessage message = new ModeMessage();
        message.timer.start();
        running = message;
    }

    /** On Audi's timer thread: one round on the thread of the menus, never two waiting. */
    public void fireTimer(Timer t) {
        timer.setDelay(PAUSE);
        timer.restart();
        try {
            if (!ask(System.currentTimeMillis())) return;
            EventQueue.invokeLater(this);
        } catch (Throwable error) { answered(); }  // next time again
    }
    public void cancelTimer(Timer t) { }

    private synchronized boolean ask(long now) {
        if (asked && now >= askedAt && now - askedAt < LOST) return false;
        asked = true;
        askedAt = now;
        return true;
    }

    private synchronized void answered() { asked = false; }

    public void run() {
        answered();
        try { round(); } catch (Throwable ignored) { }   // never disturb the menus
    }

    /** The first mode after the start is no change. While the cluster sleeps a change is only remembered. */
    private void round() {
        int mode = ((ChoiceModelGUI) FwHMI.getHMIServiceImpl().getModel(MODE)).getValue();
        if (mode < 2 || mode > 7 || mode == last) return;
        boolean changed = last >= 0;
        last = mode;
        if (changed && NAME[mode] != null && CombiDriver.getInstance().isCombiPowerStateOn())
            CombiFrameStatusHandler.getInstance().showMMIHintFrame(TITLE, TITLE + "\n" + NAME[mode]);
    }
}
