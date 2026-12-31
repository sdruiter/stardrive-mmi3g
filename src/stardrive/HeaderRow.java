package stardrive;

import de.audi.atip.hmi.combi.ddp2.CombiSignConverter;
import de.audi.atip.hmi.modelaccess.ChoiceModelGUI;
import de.audi.atip.timer.Timer;
import de.audi.atip.timer.TimerListener;
import de.audi.tghu.combi.ddp2.CombiUtils;
import de.audi.tghu.combi.ddp2.commandpool.CommandTypeApplicationStatusUpdate;
import de.audi.tghu.combi.ddp2.dsi.CombiDSIConnector;
import de.audi.tghu.fwhmi.EventQueue;
import de.audi.tghu.fwhmi.FwHMI;
import org.dsi.ifc.datadisplayddp2.DSIDataDisplayDDP2;

/**
 * Once per second, on the thread of Audi's menus: puts HeaderDisplay in between if it is not there, and gives it the
 * Drive Select mode the car reported, as one letter: three became "..." on a real cluster. The place of NAV stays Audi's.
 * Only reads. Only in the jar when it is built with --letter.
 */
public final class HeaderRow implements TimerListener, Runnable {
    private static final int MODE = @MODE@;        // the choice in the Drive Select menu; follows the car. 6 is race: no letter, never tried
    private static final String[] NAME = {null, null, "E", "C", "A", "D", null, "I"};
    private static final int NAV_SIGN = 121;
    private static final long SECOND = 1000;
    private static final long FIRST = 20000;      // after the keys are connected, so the menus can start first
    private static final long LOST = 10000;       // a round that did not come by then never comes
    private static HeaderRow running;

    private final Timer timer;
    private boolean asked;                        // a round waits in the queue of the menus
    private long askedAt;

    private HeaderRow(long first) {
        timer = new Timer("stardrive", first, true, this);
    }

    /** For the key class, when Audi connects the keys: Audi's queue of the menus is there by then. A second call does nothing. */
    public static void start() { start(FIRST); }
    public static synchronized void start(long first) {
        if (running != null) return;
        HeaderRow row = new HeaderRow(first);
        row.timer.start();
        running = row;
    }

    /** On Audi's timer thread: once per second one round on the thread of the menus, never two waiting. */
    public void fireTimer(Timer t) {
        timer.setDelay(SECOND);
        timer.restart();
        try {
            if (!ask(System.currentTimeMillis())) return;
            EventQueue.invokeLater(this);
        } catch (Throwable error) { answered(); }  // next second again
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
        try { round(System.currentTimeMillis()); } catch (Throwable ignored) { }   // never disturb the menus
    }

    private void round(long now) {
        CombiDSIConnector connector = CombiDSIConnector.getInstance();
        DSIDataDisplayDDP2 display = connector.getDSI();
        if (display == null) return;              // not there yet, or gone for a moment
        if (!(display instanceof HeaderDisplay)) {
            HeaderDisplay ours = new HeaderDisplay(display);
            ours.before(CombiUtils.getCurrentPhoneIcon(), CombiSignConverter.convertSign(NAV_SIGN));
            if (connector.getDSI() != display) return;   // Audi just changed it: next round
            connector.setDSI(ours);
            if (connector.getDSI() != ours) return;   // not let in: do nothing
            display = ours;
        }
        HeaderDisplay header = (HeaderDisplay) display;
        int mode = -1;
        try { mode = ((ChoiceModelGUI) FwHMI.getHMIServiceImpl().getModel(MODE)).getValue(); } catch (Throwable ignored) { }   // menus not ready
        header.value(HeaderDisplay.PHONE, mode >= 0 && mode < NAME.length ? NAME[mode] : null, now);
        header.busy(CombiUtils.convertCallState(CommandTypeApplicationStatusUpdate.getCallState()) > 1,
                    CommandTypeApplicationStatusUpdate.getRgState() > 1);
        header.tick(now);
    }
}
