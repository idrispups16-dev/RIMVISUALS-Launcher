package xyz.rimvisuals;

import org.junit.jupiter.api.Test;
import xyz.rimvisuals.core.RabbitModel;

import static org.junit.jupiter.api.Assertions.*;

class RabbitModelTest {
    private static int at(int[] px, int x, int y) { return px[y * RabbitModel.SIZE + x]; }

    @Test void sheetHasEveryRegionOfThePlayerModelOpaque() {
        int[] px = RabbitModel.skin();
        assertEquals(64 * 64, px.length);
        int[][] regions = {{0, 0, 32, 16}, {16, 16, 24, 16}, {40, 16, 16, 16}, {0, 16, 16, 16}, {32, 48, 16, 16}, {16, 48, 16, 16}};
        for (int[] r : regions) for (int y = r[1]; y < r[1] + r[3]; y++) for (int x = r[0]; x < r[0] + r[2]; x++)
            assertEquals(0xFF, at(px, x, y) >>> 24, "opaque at " + x + "," + y);
    }

    @Test void faceAndBellyMatchTheReference() {
        int[] px = RabbitModel.skin();
        assertEquals(RabbitModel.EYE, at(px, 9, 11));
        assertEquals(RabbitModel.EYE, at(px, 14, 11));
        assertEquals(RabbitModel.TEETH, at(px, 11, 14));
        assertEquals(RabbitModel.MUZZLE, at(px, 10, 13));
        assertEquals(RabbitModel.BELLY, at(px, 23, 25));
        assertEquals(RabbitModel.FUR, at(px, 33, 25), "back of the body is plain fur");
        assertEquals(RabbitModel.FUR, at(px, 26, 9 + 0), "back of head has no face");
    }

    @Test void earsAreTallNarrowAndSymmetric() {
        var e = RabbitModel.EARS;
        assertEquals(2, e.size());
        assertEquals(-e.get(0).x(), e.get(1).x(), 1e-6);
        for (var ear : e) { assertTrue(ear.h() > ear.w() * 3f); assertTrue(ear.h() >= 8f && ear.h() <= 12f); }
    }
}
