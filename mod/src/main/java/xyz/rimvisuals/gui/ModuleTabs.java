package xyz.rimvisuals.gui;

import xyz.rimvisuals.core.Module;

/**
 * Module tabs of the ClickGUI, in the order required by the spec: All, Visual, Interface, Utilities, Servers, Sound.
 * Every module belongs to exactly one of the five specific tabs and always shows under "All".
 */
public final class ModuleTabs {
    public static final String[] NAMES = {"All", "Visual", "Interface", "Utilities", "Servers", "Sound"};
    public static final int ALL = 0, VISUAL = 1, INTERFACE = 2, UTILITIES = 3, SERVERS = 4, SOUND = 5;

    private ModuleTabs() {}

    /** The specific tab (1..5) of a module. Server helpers by id prefix, sound by id, then by category. */
    public static int of(Module m) {
        String id = m.id;
        if (id.startsWith("hw_") || id.startsWith("ft_") || id.equals("server_helper")) return SERVERS;
        if (id.equals("sound_controller") || id.startsWith("sound")) return SOUND;
        return switch (m.category) {
            case HUD, INTERFACE -> INTERFACE;
            case OPTIMIZATION, UTILITIES -> UTILITIES;
            default -> VISUAL;                      // VISUALS, VIEWMODEL, SWING, SHADER_HANDS
        };
    }

    public static boolean matches(int tab, Module m) { return tab == ALL || of(m) == tab; }
}
