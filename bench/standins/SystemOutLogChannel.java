package de.audi.atip.base;

import de.audi.atip.log.NullLogChannel;

/** Bench only. Audi's own class with this name is not in the car's software. Writes the log lines to the bench's log file. */
public class SystemOutLogChannel extends NullLogChannel {
    private void line(int level, String text, Object[] with) {
        for (int i = 0; i < with.length; i++) text = text.replace("%" + (i + 1), String.valueOf(with[i]));
        System.out.println((level <= 10000 ? "ERROR " : level <= 100000 ? "WARN " : "") + text);
    }
    public void log(int l, String s) { line(l, s, new Object[0]); }
    public void log(int l, String s, long a) { line(l, s, new Object[] {a}); }
    public void log(int l, String s, boolean a) { line(l, s, new Object[] {a}); }
    public void log(int l, String s, Object a) { line(l, s, new Object[] {a}); }
    public void log(int l, String s, long a, long b) { line(l, s, new Object[] {a, b}); }
    public void log(int l, String s, long a, long b, long c) { line(l, s, new Object[] {a, b, c}); }
    public void log(int l, String s, Object a, long b) { line(l, s, new Object[] {a, b}); }
    public void log(int l, String s, Object a, long b, long c) { line(l, s, new Object[] {a, b, c}); }
    public void log(int l, String s, Object a, Object b) { line(l, s, new Object[] {a, b}); }
    public void log(int l, Throwable t) { line(l, "exception", new Object[0]); t.printStackTrace(System.out); }
    public void log(int l, String s, Throwable t) { line(l, s, new Object[0]); t.printStackTrace(System.out); }
}
