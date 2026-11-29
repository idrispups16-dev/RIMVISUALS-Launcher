package xyz.rimvisuals.core;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.Vec3d;

import java.util.ArrayList;
import java.util.List;

/**
 * Death scenes (Reaper). Each scene keeps its own position and start time, so removing the dead entity from the world does not cut it
 * short, and two kills in different places play as two independent scenes. Disabling the module or changing world clears them.
 */
public final class KillScenes {
    private record Scene(double x, double y, double z, long t0, int accent, boolean preview) {}

    private static final int MAX = 6;
    private static final List<Scene> SCENES = new ArrayList<>();

    private KillScenes() {}

    public static synchronized void spawn(double x, double y, double z, int accent, boolean preview) {
        if (SCENES.size() >= MAX) SCENES.remove(0);
        SCENES.add(new Scene(x, y, z, System.nanoTime(), accent & 0xFFFFFF, preview));
    }

    public static synchronized void clear() { SCENES.clear(); }
    public static synchronized int active() { return SCENES.size(); }

    /** "Show effect": plays the same scene, with the same colour, a few blocks in front of the player. */
    public static void preview(MinecraftClient mc, int accent) {
        if (mc.player == null || mc.world == null) return;
        double yaw = Math.toRadians(mc.player.getYaw());
        spawn(mc.player.getX() - Math.sin(yaw) * 3.0, mc.player.getY(), mc.player.getZ() + Math.cos(yaw) * 3.0, accent, true);
    }

    public static void draw(MatrixStack matrices, OrderedRenderCommandQueue queue, Vec3d cam) {
        List<Scene> copy;
        synchronized (KillScenes.class) {
            if (SCENES.isEmpty()) return;
            if (!Modules.KILL_EFFECTS.isActive() && SCENES.stream().noneMatch(Scene::preview)) { SCENES.clear(); return; }
            copy = new ArrayList<>(SCENES);
        }
        long now = System.nanoTime();
        List<Scene> done = new ArrayList<>();
        for (Scene s : copy) {
            float age = (now - s.t0()) / 1e9f;
            var st = ReaperTimeline.at(age);
            if (st.done()) { done.add(s); continue; }
            double dx = s.x() - cam.x, dy = s.y() - cam.y, dz = s.z() - cam.z;
            if (dx * dx + dy * dy + dz * dz > 96 * 96) continue;
            float yaw = (float) Math.atan2(cam.x - s.x(), cam.z - s.z());
            var quads = ReaperModel.build(st, age, s.accent());
            if (quads.isEmpty()) continue;
            matrices.push();
            matrices.translate(dx, dy, dz);
            final float fy = yaw;
            queue.submitCustom(matrices, RenderLayers.debugQuads(), (entry, v) -> {
                var mat = entry.getPositionMatrix();
                for (var q : quads) {
                    for (int i = 0; i < 4; i++) {
                        float[] w = ReaperModel.toWorld(q.p[i * 3], q.p[i * 3 + 2], fy);
                        v.vertex(mat, w[0], q.p[i * 3 + 1], w[1]).color(q.c[i]);
                    }
                }
            });
            matrices.pop();
        }
        if (!done.isEmpty()) synchronized (KillScenes.class) { SCENES.removeAll(done); }
    }
}
