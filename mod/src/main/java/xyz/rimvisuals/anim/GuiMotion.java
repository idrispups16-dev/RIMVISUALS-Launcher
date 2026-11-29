package xyz.rimvisuals.anim;

/**
 * ClickGUI open/close motion. Starting values come from the reference concept clip (panel fades in and rises a few pixels,
 * about a fifth of a second, decelerating) and the written requirement: 6-10 px, 160-220 ms. They are tuning constants, not
 * measurements of any other product. Closing runs the same path backwards; a second Shift press mid-way reverses from the
 * current point because {@link Transition} keeps a single progress value.
 */
public final class GuiMotion {
    public static final float OPEN_SEC = .20f, CLOSE_SEC = .16f, RISE_PX = 8f, SCALE_HIDDEN = .985f;
    private GuiMotion() {}

    public static Transition create() {
        return new Transition(OPEN_SEC, CLOSE_SEC).curve(Curve.CUBIC_OUT).hiddenState(0f, SCALE_HIDDEN, 0f, RISE_PX);
    }
}
