package xyz.rimvisuals.core;

import java.util.ArrayList;
import java.util.List;

/**
 * Geometry of the Reaper: hooded cloak without legs (fades to nothing at the hem), a scythe held at the side and a ground ring.
 * Own design (original silhouette: dark tapered cloak, hood, curved blade). Coordinates are blocks relative to the death point,
 * with +x to the viewer's right and +z towards the viewer; {@link #toWorld} turns that into world offsets for a given yaw.
 */
public final class ReaperModel {
    public static final class Quad {
        public final float[] p = new float[12];
        public final int[] c = new int[4];
    }

    private ReaperModel() {}

    private static int argb(int rgb, float a) { return (Math.round(255 * Math.max(0f, Math.min(1f, a))) << 24) | (rgb & 0xFFFFFF); }

    private static void quad(List<Quad> out, float[] v, int c0, int c1, int c2, int c3) {
        Quad q = new Quad();
        System.arraycopy(v, 0, q.p, 0, 12);
        q.c[0] = c0; q.c[1] = c1; q.c[2] = c2; q.c[3] = c3;
        out.add(q);
    }

    /** A slanted frustum (4 sides) between two rectangles; bottom colours may differ from top (used for the fading hem). */
    private static void frustum(List<Quad> out, float y0, float w0, float d0, float y1, float w1, float d1, float xOff1, int cBottom, int cTop) {
        float[][] b = {{-w0, y0, -d0}, {w0, y0, -d0}, {w0, y0, d0}, {-w0, y0, d0}};
        float[][] t = {{xOff1 - w1, y1, -d1}, {xOff1 + w1, y1, -d1}, {xOff1 + w1, y1, d1}, {xOff1 - w1, y1, d1}};
        for (int i = 0; i < 4; i++) {
            int j = (i + 1) % 4;
            quad(out, new float[]{b[i][0], b[i][1], b[i][2], b[j][0], b[j][1], b[j][2], t[j][0], t[j][1], t[j][2], t[i][0], t[i][1], t[i][2]}, cBottom, cBottom, cTop, cTop);
        }
        quad(out, new float[]{t[0][0], t[0][1], t[0][2], t[1][0], t[1][1], t[1][2], t[2][0], t[2][1], t[2][2], t[3][0], t[3][1], t[3][2]}, cTop, cTop, cTop, cTop);
    }

    /** Thin flat bar from (x0,y0) to (x1,y1) in the viewer plane at depth z, thickness t. */
    private static void bar(List<Quad> out, float x0, float y0, float x1, float y1, float z, float t, int c0, int c1) {
        float dx = x1 - x0, dy = y1 - y0, len = (float) Math.sqrt(dx * dx + dy * dy);
        if (len < 1e-5f) return;
        float nx = -dy / len * t, ny = dx / len * t;
        quad(out, new float[]{x0 - nx, y0 - ny, z, x0 + nx, y0 + ny, z, x1 + nx, y1 + ny, z, x1 - nx, y1 - ny, z}, c0, c0, c1, c1);
    }

    /** Pivot (hand) of the scythe in model space. */
    public static final float HAND_X = .52f, HAND_Y = 1.00f, HAND_Z = .12f;

    private static void scythe(List<Quad> out, float angle, float a, int accent) {
        float sx = (float) Math.sin(angle), cx = (float) Math.cos(angle);
        // handle: from 0.7 below the hand to 1.15 above it, rotated by angle around the hand
        float bx = HAND_X - sx * -.55f, by = HAND_Y + cx * -.55f, tx = HAND_X + sx * 1.0f, ty = HAND_Y + cx * 1.0f;
        bar(out, bx, by, tx, ty, HAND_Z, .028f, argb(0x2a2018, a), argb(0x2a2018, a));
        // blade: curved strip hanging from the handle top, bending towards the figure; each segment turns a bit more
        float px = tx, py = ty, dir = angle + 1.25f;                       // blade leaves the handle almost at a right angle
        for (int i = 0; i < 6; i++) {
            float len = .17f, w = .045f * (1f - i * .11f);
            float nx = px + (float) Math.sin(dir) * len, ny = py + (float) Math.cos(dir) * len;
            int edge = i >= 3 ? argb(accent, a * .95f) : argb(0xb8bcc4, a);
            bar(out, px, py, nx, ny, HAND_Z, w, argb(0x9aa0aa, a), edge);
            px = nx; py = ny; dir += .42f;
        }
    }

    /** Whole figure for one state. {@code accent} is the user colour (ring, blade edge, eyes). */
    public static List<Quad> build(ReaperTimeline.State s, float age, int accent) {
        List<Quad> out = new ArrayList<>(96);
        float a = s.alpha();
        if (a <= .004f && s.ring() <= .004f) return out;
        float y0 = s.rise(), k = s.cloak();
        int hem = argb(0x050507, 0f), dark = argb(0x08080b, a * .96f), mid = argb(0x14141a, a * .96f);
        // cloak: wide at the shoulders, narrow ragged hem that dissolves
        frustum(out, y0 + .12f, .46f, .30f, y0 + 1.05f * k, .30f, .20f, 0f, hem, mid);
        frustum(out, y0 + 1.0f * k, .30f, .20f, y0 + 1.55f * k, .30f, .20f, 0f, mid, dark);
        // hood and the dark face opening with two eyes
        float hy = y0 + 1.55f * k;
        frustum(out, hy - .02f, .26f, .24f, hy + .52f, .20f, .20f, 0f, dark, mid);
        float eyeY = hy + .22f;
        for (float ex : new float[]{-.09f, .09f})
            quad(out, new float[]{ex - .035f, eyeY, .245f, ex + .035f, eyeY, .245f, ex + .035f, eyeY + .05f, .245f, ex - .035f, eyeY + .05f, .245f}, argb(accent, a), argb(accent, a), argb(accent, a), argb(accent, a));
        // sleeve towards the hand
        bar(out, .24f, hy - .10f, HAND_X, HAND_Y + .03f, HAND_Z, .085f, dark, mid);
        // scythe and its fading swing trail
        scythe(out, s.scythe(), a, accent);
        if (s.trail() > .01f) {
            for (int i = 1; i <= 7; i++) {
                float past = ReaperTimeline.scytheAngle(Math.max(0f, age - i * .024f));
                scytheTrail(out, past, s.trail() * a * (1f - i / 8f) * .55f, accent);
            }
        }
        // ground ring (flat), drawn at the death point
        if (s.ring() > .004f) ring(out, s.ring(), .75f + .08f * (float) Math.sin(age * 6f), accent);
        return out;
    }

    private static void scytheTrail(List<Quad> out, float angle, float a, int accent) {
        float sx = (float) Math.sin(angle), cx = (float) Math.cos(angle);
        float tx = HAND_X + sx * 1.0f, ty = HAND_Y + cx * 1.0f;
        float px = tx, py = ty, dir = angle + 1.25f;
        for (int i = 0; i < 6; i++) {
            float nx = px + (float) Math.sin(dir) * .17f, ny = py + (float) Math.cos(dir) * .17f;
            bar(out, px, py, nx, ny, HAND_Z, .05f, argb(accent, a), argb(accent, a * .6f));
            px = nx; py = ny; dir += .42f;
        }
    }

    private static void ring(List<Quad> out, float a, float r, int accent) {
        int n = 24;
        for (int i = 0; i < n; i++) {
            double a0 = i * 2 * Math.PI / n, a1 = (i + 1) * 2 * Math.PI / n;
            float c0 = (float) Math.cos(a0), s0 = (float) Math.sin(a0), c1 = (float) Math.cos(a1), s1 = (float) Math.sin(a1);
            float ri = r - .05f, ro = r + .02f, y = .015f;
            int col = argb(accent, a * .8f);
            quad(out, new float[]{c0 * ri, y, s0 * ri, c0 * ro, y, s0 * ro, c1 * ro, y, s1 * ro, c1 * ri, y, s1 * ri}, col, col, col, col);
        }
    }

    /** Model-space offset (x right, z to viewer) to world offset for a viewer yaw = atan2(dx, dz) towards the camera. */
    public static float[] toWorld(float x, float z, float yaw) {
        float c = (float) Math.cos(yaw), s = (float) Math.sin(yaw);
        return new float[]{x * c + z * s, -x * s + z * c};
    }
}
