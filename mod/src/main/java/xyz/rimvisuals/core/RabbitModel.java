package xyz.rimvisuals.core;

import java.util.List;

/**
 * "Rabbit" custom character: a standard 64x64 player skin sheet (so the normal player model, hitbox and animations stay) plus two
 * long ears attached on top of the head. Proportions, colours and the face are taken from the two owner screenshots (front and back):
 * light grey-white body, head as wide as the body, two tall narrow ears, brown belly patch, blue eyes, brown muzzle with teeth.
 * The texture is drawn here procedurally, so it is our own asset. The look is PRELIMINARY until compared in game.
 */
public final class RabbitModel {
    public static final int SIZE = 64;
    public static final int FUR = 0xFFDCDCE0, FUR_SHADE = 0xFFC4C4CA, PAW = 0xFFB8B8C0, BELLY = 0xFF8C6D58, EYE = 0xFF5FA2E6, EYE_W = 0xFFEFF3F8,
            MUZZLE = 0xFF7B4B3B, MUZZLE_D = 0xFF5A3329, TEETH = 0xFFF5F5F5, EAR_IN = 0xFFD9A3AE;

    /** Ear box in head-local units (1 unit = 1 skin pixel = 1/16 block): x centre offset, width, height, depth; base sits on top of the head. */
    public record Ear(float x, float w, float h, float d) {}
    public static final List<Ear> EARS = List.of(new Ear(-2.2f, 2.4f, 9f, 1.2f), new Ear(2.2f, 2.4f, 9f, 1.2f));

    private RabbitModel() {}

    private static void fill(int[] px, int x0, int y0, int w, int h, int c) {
        for (int y = y0; y < y0 + h; y++) for (int x = x0; x < x0 + w; x++) px[y * SIZE + x] = c;
    }

    public static int[] skin() {
        int[] px = new int[SIZE * SIZE];
        fill(px, 0, 0, SIZE, SIZE, 0);                          // everything not used by the model stays transparent
        // head (0,0)-(32,16), body (16,16)-(40,32), right arm (40,16)-(56,32), right leg (0,16)-(16,32), left arm (32,48)-(48,64), left leg (16,48)-(32,64)
        fill(px, 0, 0, 32, 16, FUR);
        fill(px, 16, 16, 24, 16, FUR);
        fill(px, 40, 16, 16, 16, FUR);
        fill(px, 0, 16, 16, 16, FUR);
        fill(px, 32, 48, 16, 16, FUR);
        fill(px, 16, 48, 16, 16, FUR);
        // shading: sides of limbs a little darker, paws/feet darker
        fill(px, 40, 28, 16, 4, PAW); fill(px, 32, 60, 16, 4, PAW);          // hands (arm bottoms)
        fill(px, 0, 28, 16, 4, PAW); fill(px, 16, 60, 16, 4, PAW);           // feet (leg bottoms)
        fill(px, 16, 16, 24, 2, FUR_SHADE);                                  // under the head
        // face: front of the head is (8,8)-(16,16)
        int fx = 8, fy = 8;
        for (int dx : new int[]{1, 6}) { px[(fy + 3) * SIZE + fx + dx] = EYE; px[(fy + 2) * SIZE + fx + dx] = EYE_W; }
        fill(px, fx + 2, fy + 4, 4, 1, MUZZLE);
        fill(px, fx + 1, fy + 5, 6, 2, MUZZLE);
        fill(px, fx + 2, fy + 7, 4, 1, MUZZLE_D);
        px[(fy + 6) * SIZE + fx + 3] = TEETH; px[(fy + 6) * SIZE + fx + 4] = TEETH;
        // belly patch on the front of the body (20,20)-(28,32)
        fill(px, 22, 23, 4, 6, BELLY); fill(px, 23, 22, 2, 1, BELLY); fill(px, 23, 29, 2, 1, BELLY);
        return px;
    }
}
