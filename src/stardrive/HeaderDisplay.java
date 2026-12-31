package stardrive;

import de.audi.tghu.combi.ddp2.CombiCommandQueue;
import de.audi.tghu.combi.ddp2.CombiDriver;
import org.dsi.ifc.base.DSIFatalException;
import org.dsi.ifc.base.DSINonFatalException;
import org.dsi.ifc.datadisplayddp2.DSIDataDisplayDDP2;

/**
 * Shows short values of ours in the header row of the cluster: in the place of the phone icon and of the word NAV.
 * This project only uses the place of the phone icon.
 * value() only stores; tick() decides and sends. The caller gives the time in milliseconds.
 * Audi's own text comes back during a call (phone) or a route (navigation), when our value is old or missing, and
 * when switched off. Everything else passes unchanged.
 */
public final class HeaderDisplay extends ThroughDisplay {
    /** Audi's status line, and the cells in it that can be ours. */
    private static final short HEADER = 4;
    public static final short PHONE = 1, NAVIGATION = 2;
    private static final int LONGEST = 8;
    // PAUSE is under a second: rounds one second apart can come a little early, and then no number may be skipped.
    private static final long PAUSE = 800, OLD = 5000, JITTER = 200;

    private final Cell phone = new Cell(PHONE), navigation = new Cell(NAVIGATION);
    private boolean on = true;

    public HeaderDisplay(DSIDataDisplayDDP2 audi) { super(audi); }

    /** What Audi wrote before we came in between. */
    public synchronized void before(String phoneIcon, String navigationSign) {
        if (phone.audiText == null) phone.audiText = phoneIcon;
        if (navigation.audiText == null) navigation.audiText = navigationSign;
    }

    /** Every round, before tick(): is a call or route going on? Audi does not always send that to the cluster. */
    public synchronized void busy(boolean call, boolean route) {
        phone.busy(call);
        navigation.busy(route);
    }

    /** A text that is too long is no value: a cut number would be a wrong number. */
    public synchronized void value(short cell, String text, long now) {
        Cell c = cell == PHONE ? phone : navigation;
        c.value = text == null || text.trim().length() == 0 || text.length() > LONGEST ? null : text;
        c.valueAt = now;
    }

    /** Audi's own text back at once, or at the next tick when the cluster cannot take it now. New values do nothing until on(). */
    public synchronized void off() {
        on = false;
        phone.giveBack();
        navigation.giveBack();
    }

    public synchronized void on() { on = true; }

    public synchronized void tick(long now) {
        phone.tick(now);
        navigation.tick(now);
    }

    public synchronized void setText(short frame, short cell, String text, short style, boolean now)
            throws DSINonFatalException, DSIFatalException {
        audi.setText(frame, cell, text, style, now);   // on an error ours can still be there, so nothing is noted
        if (frame == HEADER && cell == PHONE) phone.audiWrites(text, style);
        if (frame == HEADER && cell == NAVIGATION) navigation.audiWrites(text, style);
    }

    /** 0 and 1: no route. While one is calculated or active, the navigation cell is Audi's. */
    public synchronized void setNaviState(short state, short guidance) throws DSINonFatalException, DSIFatalException {
        try {
            audi.setNaviState(state, guidance);
        } finally {
            navigation.busy(guidance > 1);
        }
    }

    /** 0 and 1: no call. While dialling, ringing or calling, the phone cell is Audi's. */
    public synchronized void setPhoneState(short state, short call, short type) throws DSINonFatalException, DSIFatalException {
        try {
            audi.setPhoneState(state, call, type);
        } finally {
            phone.busy(call > 1);
        }
    }

    private final class Cell {
        final short place;
        String audiText;        // what Audi wrote last; null: nothing yet
        short audiStyle;
        boolean busy;           // Audi needs the cell
        String value;           // null: no value
        long valueAt;
        String shown;           // our text in the cell; null: Audi's, or not known after sleep
        boolean mayRemain;      // the cluster may still hold our text
        long sentAt;
        boolean sentBefore;

        Cell(short place) { this.place = place; }

        void tick(long now) {
            if (value != null && (now < valueAt - JITTER || now - valueAt > OLD)) value = null;
            if (!CombiDriver.getInstance().isCombiPowerStateOn()) {
                shown = null;                   // send again after waking up
                return;
            }
            if (audiText == null) return;       // we could not give anything back
            if (!on || value == null || busy) { giveBack(); return; }
            if (value.equals(shown)) return;
            if (sentBefore && now >= sentAt && now - sentAt < PAUSE) return;
            if (!send(value, (short) 0)) return;
            shown = value;
            mayRemain = true;
            sentAt = now;
            sentBefore = true;
        }

        /** Audi's text always passes and ours returns at the next tick: after a sleep that no tick saw, ours may be old. */
        void audiWrites(String text, short style) {
            audiText = text == null ? "" : text;
            audiStyle = style;
            shown = null;
            mayRemain = false;
        }

        void busy(boolean now) {
            busy = now;
            if (now) giveBack();
        }

        void giveBack() {
            if (mayRemain && send(audiText, audiStyle)) {
                shown = null;
                mayRemain = false;
            }
        }

        /** false: the cluster cannot take it now, a later tick tries again. */
        boolean send(String text, short style) {
            if (!CombiDriver.getInstance().isCombiPowerStateOn() || CombiCommandQueue.getInstance().isDSIBufferFull()) return false;
            try {
                audi.setText(HEADER, place, text, style, true);
                return true;
            } catch (DSINonFatalException e) {
                return false;
            } catch (DSIFatalException e) {
                return false;
            }
        }
    }
}
