package xyz.rimvisuals.core;

import xyz.rimvisuals.anim.Curve;

/**
 * Time law of the Reaper kill scene (seconds since the kill). Pure function of age, so the scene lasts the same wall-clock time at
 * 30 and 60 FPS and any frame can be evaluated independently. Phases follow the concept clip: appear (smoke, cloak rises, red ring),
 * wind-up (scythe lifted back), swing (fast arc, with a fading trail), hold, dissolve.
 * Durations are first values taken from a 4 fps contact sheet of that clip (about 2.7 s in total) and are tunable.
 */
public final class ReaperTimeline {
    public static final float APPEAR = .40f, WIND_END = .95f, SWING_END = 1.30f, RECOVER_END = 1.75f, DISSOLVE_AT = 2.05f, END = 2.55f;
    public static final float REST = .35f, BACK = -.95f, FRONT = 1.75f;        // scythe angle in radians, 0 = upright, + = towards the front

    public record State(float alpha, float rise, float cloak, float scythe, float ring, float smoke, float trail, boolean done) {}

    private ReaperTimeline() {}

    private static float p(float age, float a, float b) { return b <= a ? 1f : Math.max(0f, Math.min(1f, (age - a) / (b - a))); }

    public static float scytheAngle(float age) {
        if (age < APPEAR) return REST;
        if (age < WIND_END) return REST + (BACK - REST) * Curve.CUBIC_OUT.at(p(age, APPEAR, WIND_END));
        if (age < SWING_END) return BACK + (FRONT - BACK) * Curve.CUBIC_IN.at(p(age, WIND_END, SWING_END));
        if (age < RECOVER_END) return FRONT + (REST - FRONT) * Curve.SINE_IN_OUT.at(p(age, SWING_END, RECOVER_END));
        return REST;
    }

    public static State at(float age) {
        if (!(age >= 0f)) age = 0f;
        float in = Curve.SMOOTHSTEP.at(p(age, 0f, APPEAR));
        float out = 1f - Curve.SMOOTHSTEP.at(p(age, DISSOLVE_AT, END));
        float alpha = in * out;
        float rise = -.35f * (1f - Curve.CUBIC_OUT.at(p(age, 0f, APPEAR))) + .25f * Curve.QUAD_IN.at(p(age, DISSOLVE_AT, END));
        float cloak = .55f + .45f * Curve.CUBIC_OUT.at(p(age, 0f, APPEAR));
        float smoke = (1f - p(age, 0f, APPEAR * 1.6f)) * in + .25f * (1f - out);
        float swing = age >= WIND_END && age <= SWING_END + .25f ? 1f - p(age, SWING_END, SWING_END + .25f) : 0f;
        return new State(alpha, rise, cloak, scytheAngle(age), alpha, Math.max(0f, smoke), swing, age >= END);
    }
}
