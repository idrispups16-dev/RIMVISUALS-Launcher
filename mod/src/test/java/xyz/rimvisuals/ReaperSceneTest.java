package xyz.rimvisuals;

import org.junit.jupiter.api.Test;
import xyz.rimvisuals.anim.GuiMotion;
import xyz.rimvisuals.anim.Transition;
import xyz.rimvisuals.core.ReaperModel;
import xyz.rimvisuals.core.ReaperTimeline;

import static org.junit.jupiter.api.Assertions.*;

class ReaperSceneTest {
    @Test void sceneAppearsActsAndDisappears() {
        assertEquals(0f, ReaperTimeline.at(0f).alpha(), 1e-6);
        assertTrue(ReaperTimeline.at(.2f).alpha() > 0f && ReaperTimeline.at(.2f).alpha() < 1f);
        assertEquals(1f, ReaperTimeline.at(1.2f).alpha(), 1e-6);
        assertTrue(ReaperTimeline.at(2.3f).alpha() < 1f);
        assertEquals(0f, ReaperTimeline.at(ReaperTimeline.END).alpha(), 1e-6);
        assertTrue(ReaperTimeline.at(ReaperTimeline.END).done());
        assertFalse(ReaperTimeline.at(ReaperTimeline.END - .01f).done());
    }

    @Test void scytheWindsUpSwingsAndReturns() {
        float rest = ReaperTimeline.scytheAngle(0f), back = ReaperTimeline.scytheAngle(ReaperTimeline.WIND_END), front = ReaperTimeline.scytheAngle(ReaperTimeline.SWING_END);
        assertEquals(ReaperTimeline.REST, rest, 1e-5);
        assertEquals(ReaperTimeline.BACK, back, 1e-4);
        assertEquals(ReaperTimeline.FRONT, front, 1e-4);
        assertEquals(ReaperTimeline.REST, ReaperTimeline.scytheAngle(ReaperTimeline.RECOVER_END + .1f), 1e-5);
        // the swing is the fastest part: angular speed there exceeds the wind-up's
        float swingSpeed = (ReaperTimeline.scytheAngle(1.25f) - ReaperTimeline.scytheAngle(1.15f)) / .1f;
        float windSpeed = Math.abs(ReaperTimeline.scytheAngle(.7f) - ReaperTimeline.scytheAngle(.6f)) / .1f;
        assertTrue(swingSpeed > windSpeed * 2, swingSpeed + " vs " + windSpeed);
    }

    @Test void timelineIsAPureFunctionOfTimeSoFpsDoesNotChangeDuration() {
        // stepping at 30 and 60 FPS reaches the end at the same wall-clock second (within one frame)
        for (int fps : new int[]{30, 60}) {
            float t = 0f; int frames = 0;
            while (!ReaperTimeline.at(t).done()) { t += 1f / fps; frames++; }
            assertEquals(ReaperTimeline.END, t, 1f / fps + 1e-4f, "fps " + fps);
            assertEquals(ReaperTimeline.END * fps, frames, 1.5);
        }
    }

    @Test void modelIsFiniteBoundedAndFollowsAlpha() {
        for (float age = 0; age <= ReaperTimeline.END; age += .05f) {
            var s = ReaperTimeline.at(age);
            var quads = ReaperModel.build(s, age, 0xB3122E);
            assertTrue(quads.size() < 220, "quad budget " + quads.size());
            for (var q : quads) {
                for (float v : q.p) { assertTrue(Float.isFinite(v)); assertTrue(Math.abs(v) < 6f, "size " + v); }
                for (int c : q.c) assertTrue((c >>> 24) <= Math.round(255 * Math.max(s.alpha(), s.ring())) + 1);
            }
        }
        assertTrue(ReaperModel.build(ReaperTimeline.at(1.0f), 1.0f, 0xff0000).size() > 40);
        assertTrue(ReaperModel.build(ReaperTimeline.at(ReaperTimeline.END), ReaperTimeline.END, 0xff0000).isEmpty());
    }

    @Test void trailOnlyAppearsDuringTheSwing() {
        assertEquals(0f, ReaperTimeline.at(.5f).trail(), 0f);
        assertTrue(ReaperTimeline.at(1.2f).trail() > .5f);
        assertEquals(0f, ReaperTimeline.at(2.0f).trail(), 0f);
        assertTrue(ReaperModel.build(ReaperTimeline.at(1.2f), 1.2f, 0).size() > ReaperModel.build(ReaperTimeline.at(.5f), .5f, 0).size());
    }

    @Test void billboardRotationKeepsLengthAndFacesViewer() {
        float[] w = ReaperModel.toWorld(1f, 0f, (float) Math.PI / 2);
        assertEquals(0f, w[0], 1e-5); assertEquals(-1f, w[1], 1e-5);
        float[] f = ReaperModel.toWorld(0f, 1f, .7f);             // model +z (towards viewer) maps to the camera direction (sin yaw, cos yaw)
        assertEquals(Math.sin(.7), f[0], 1e-5); assertEquals(Math.cos(.7), f[1], 1e-5);
    }

    @Test void clickGuiOpensInAboutAFifthOfASecondAndRises() {
        Transition t = GuiMotion.create();
        t.snap(false);
        assertEquals(GuiMotion.RISE_PX, t.offsetY(), 1e-4);
        assertEquals(0f, t.opacity(), 1e-6);
        t.show();
        t.advance(.05f);
        float early = t.opacity();
        assertTrue(early > .3f && early < 1f, "decelerating curve is already well on its way after a quarter of the time: " + early);
        t.advance(.15f);
        assertTrue(t.settled());
        assertEquals(1f, t.opacity(), 1e-6);
        assertEquals(0f, t.offsetY(), 1e-6);
        assertTrue(GuiMotion.RISE_PX >= 6f && GuiMotion.RISE_PX <= 10f && GuiMotion.OPEN_SEC >= .16f && GuiMotion.OPEN_SEC <= .22f);
    }

    @Test void secondShiftPressReversesFromTheCurrentPoint() {
        Transition t = GuiMotion.create();
        t.snap(false);
        t.show(); t.advance(.10f);
        float mid = t.raw();
        assertTrue(mid > 0f && mid < 1f);
        t.hide();
        assertEquals(mid, t.raw(), 0f, "no jump when direction changes");
        t.advance(.02f);
        assertTrue(t.raw() < mid);
        t.show(); t.advance(.01f);
        assertTrue(t.raw() > 0f);
    }
}
