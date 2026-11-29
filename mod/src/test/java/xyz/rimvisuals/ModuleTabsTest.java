package xyz.rimvisuals;

import org.junit.jupiter.api.Test;
import xyz.rimvisuals.core.Module;
import xyz.rimvisuals.gui.ModuleTabs;

import static org.junit.jupiter.api.Assertions.*;

class ModuleTabsTest {
    private static Module m(String id, Module.Category c) { return new Module(id, id, "", c); }

    @Test void tabOrderMatchesTheSpec() {
        assertArrayEquals(new String[]{"All", "Visual", "Interface", "Utilities", "Servers", "Sound"}, ModuleTabs.NAMES);
    }

    @Test void everyModuleIsInExactlyOneSpecificTabAndAlwaysInAll() {
        for (Module.Category c : Module.Category.values()) {
            for (String id : new String[]{"x", "hw_events", "ft_helper", "sound_controller"}) {
                Module mod = m(id, c);
                int hits = 0;
                for (int t = 1; t < ModuleTabs.NAMES.length; t++) if (ModuleTabs.matches(t, mod)) hits++;
                assertEquals(1, hits, id + "/" + c);
                assertTrue(ModuleTabs.matches(ModuleTabs.ALL, mod));
            }
        }
    }

    @Test void examples() {
        assertEquals(ModuleTabs.VISUAL, ModuleTabs.of(m("kill_effects", Module.Category.VISUALS)));
        assertEquals(ModuleTabs.VISUAL, ModuleTabs.of(m("viewmodel", Module.Category.VIEWMODEL)));
        assertEquals(ModuleTabs.INTERFACE, ModuleTabs.of(m("armor_hud", Module.Category.HUD)));
        assertEquals(ModuleTabs.UTILITIES, ModuleTabs.of(m("zoom", Module.Category.UTILITIES)));
        assertEquals(ModuleTabs.SERVERS, ModuleTabs.of(m("hw_cooldowns", Module.Category.HUD)));
        assertEquals(ModuleTabs.SOUND, ModuleTabs.of(m("sound_controller", Module.Category.UTILITIES)));
    }
}
