package xyz.rimvisuals.modules;

import net.minecraft.client.MinecraftClient;
import xyz.rimvisuals.core.KillScenes;
import xyz.rimvisuals.core.Module;
import xyz.rimvisuals.core.Setting;

/**
 * Death effect at the place where your last target dies (health reaches 0 within 6 s of your hit; client-side estimate).
 * Mode "Particles" keeps the original burst. Mode "Figure" plays a short scene with a figure (Reaper: appears, winds up,
 * swings the scythe, dissolves). Old configs have no "Mode" key, so they keep the particle burst.
 */
public final class KillEffects extends Module {
    public static final String[] FIGURES = {"Reaper"};                // stable ids; only figures that exist are listed

    public final Setting.Mode mode = add(new Setting.Mode("Mode", 0, "Particles", "Figure"));
    public final Setting.Mode figure = add(new Setting.Mode("Figure", 0, FIGURES));
    public final Setting.Bool customColor = add(new Setting.Bool("Custom color", false));
    public final Setting.Color color = add(new Setting.Color("Color", 0xA855F7));
    public final Setting.Num count = add(new Setting.Num("Particles", 24, 4, 60, 1));
    public final Setting.Num size = add(new Setting.Num("Size", 1.2, .3, 2.5, .1));
    public final Setting.Num spread = add(new Setting.Num("Spread", .25, .05, .6, .01));
    public final Setting.Bool preview = add(new Setting.Bool("Show effect", false));

    public static final int REAPER_RED = 0xC0182E;

    public KillEffects() {
        super("kill_effects", "Kill Effect", "Scene at the place where your last target dies: particle burst or a figure (Reaper) that appears, swings its scythe and dissolves.", Category.VISUALS);
        enabled = false;
        syncVisibility();
    }

    public boolean figureMode() { return mode.index == 1; }

    /** Colour of the scene accent: the user's colour when "Custom color" is on, the figure's own otherwise. */
    public int sceneColor() { return customColor.value ? color.rgb : REAPER_RED; }

    /** Settings that do not apply to the current mode are hidden (the figure list only exists in Figure mode). */
    public void syncVisibility() {
        boolean fig = figureMode();
        figure.hidden = !fig;
        customColor.hidden = !fig;
        color.hidden = fig && !customColor.value;
        count.hidden = fig; size.hidden = fig; spread.hidden = fig;
    }

    /** Called every client tick: handles the momentary "Show effect" switch and keeps visibility current. */
    public void poll(MinecraftClient mc) {
        syncVisibility();
        if (preview.value) {
            preview.value = false;
            if (figureMode()) KillScenes.preview(mc, sceneColor());
        }
    }

}
