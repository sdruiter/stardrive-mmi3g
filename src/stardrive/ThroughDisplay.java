package stardrive;

import org.dsi.ifc.base.DSIFatalException;
import org.dsi.ifc.base.DSIListener;
import org.dsi.ifc.base.DSINonFatalException;
import org.dsi.ifc.datadisplayddp2.CDisplayRequest;
import org.dsi.ifc.datadisplayddp2.CUpdateRequest;
import org.dsi.ifc.datadisplayddp2.DSIDataDisplayDDP2;

/** Stands between Audi's menus and the cluster and passes every message on, unchanged. */
public class ThroughDisplay implements DSIDataDisplayDDP2 {
    protected final DSIDataDisplayDDP2 audi;

    protected ThroughDisplay(DSIDataDisplayDDP2 audi) {
        if (audi == null) throw new IllegalArgumentException("no display");
        this.audi = audi;
    }

    public void setText(short a, short b, String c, short d, boolean e) throws DSINonFatalException, DSIFatalException { audi.setText(a, b, c, d, e); }
    public void getDisplayStatus() throws DSINonFatalException, DSIFatalException { audi.getDisplayStatus(); }
    public void setHMIState(short a, short b, short c) throws DSINonFatalException, DSIFatalException { audi.setHMIState(a, b, c); }
    public void setNaviState(short a, short b) throws DSINonFatalException, DSIFatalException { audi.setNaviState(a, b); }
    public void setMediaState(short a) throws DSINonFatalException, DSIFatalException { audi.setMediaState(a); }
    public void setPhoneState(short a, short b, short c) throws DSINonFatalException, DSIFatalException { audi.setPhoneState(a, b, c); }
    public void setFrameStatus(CDisplayRequest a) throws DSINonFatalException, DSIFatalException { audi.setFrameStatus(a); }
    public void frameUpdate(CUpdateRequest a) throws DSINonFatalException, DSIFatalException { audi.frameUpdate(a); }
    public void setManeuver(short a, short[] b, boolean c) throws DSINonFatalException, DSIFatalException { audi.setManeuver(a, b, c); }
    public void setCompass(short a, short[] b, boolean c) throws DSINonFatalException, DSIFatalException { audi.setCompass(a, b, c); }
    public void setDistanceBar(short a, short b, boolean c, boolean d) throws DSINonFatalException, DSIFatalException { audi.setDistanceBar(a, b, c, d); }
    public void setDeviationBar(short a, byte b, boolean c, boolean d) throws DSINonFatalException, DSIFatalException { audi.setDeviationBar(a, b, c, d); }
    public void setTextStyle(short a, short b, short c, short d, boolean e) throws DSINonFatalException, DSIFatalException { audi.setTextStyle(a, b, c, d, e); }
    public void setColor(short a, short b, short[] c, boolean d) throws DSINonFatalException, DSIFatalException { audi.setColor(a, b, c, d); }
    public void setCursor(short a, short b, short c, short d, short e, boolean f) throws DSINonFatalException, DSIFatalException { audi.setCursor(a, b, c, d, e, f); }
    public void setTrafficSign(short a, short b, short c, short d, boolean e) throws DSINonFatalException, DSIFatalException { audi.setTrafficSign(a, b, c, d, e); }
    public void setLaneGuidanceHeader(short a, short b, short c, short d, short e, boolean f) throws DSINonFatalException, DSIFatalException { audi.setLaneGuidanceHeader(a, b, c, d, e, f); }
    public void setLaneGuidanceData(short a, short b, short c, short d, short[] e, boolean f) throws DSINonFatalException, DSIFatalException { audi.setLaneGuidanceData(a, b, c, d, e, f); }
    public void setCodePage(short a) throws DSINonFatalException, DSIFatalException { audi.setCodePage(a); }

    public String getName() { return audi.getName(); }
    public String getServiceAdapterVersion() { return audi.getServiceAdapterVersion(); }
    public void setNotification(short[] a, DSIListener b) throws DSINonFatalException, DSIFatalException { audi.setNotification(a, b); }
    public void setNotification(short a, DSIListener b) throws DSINonFatalException, DSIFatalException { audi.setNotification(a, b); }
    public void setNotification(DSIListener a) throws DSINonFatalException, DSIFatalException { audi.setNotification(a); }
    public void clearNotification(short[] a, DSIListener b) throws DSINonFatalException, DSIFatalException { audi.clearNotification(a, b); }
    public void clearNotification(short a, DSIListener b) throws DSINonFatalException, DSIFatalException { audi.clearNotification(a, b); }
    public void clearNotification(DSIListener a) throws DSINonFatalException, DSIFatalException { audi.clearNotification(a); }
}
