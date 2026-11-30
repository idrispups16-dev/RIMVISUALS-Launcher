"""Optional fixed color presets targeting Minecraft Java Edition 1.21.11."""

import json
import math
import random
import struct
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import zlib


NAMESPACE = "assets/minecraft"
RANGE = [75, 0]
MATERIAL_PACKS = {
    "hit-color": ("Hit-Color", "Violet entity hurt flash"),
    "weather-color": ("Weather-Color", "Mint rain and glacial snow"),
    "water-color": ("Water-Color", "Teal still and flowing water sprites"),
    "lava-color": ("Lava-Color", "Rose and amber still and flowing lava sprites"),
}

# The Java overlay texture contains red hurt pixels (ARGB B2FF0000) and separate
# white flash pixels. Use the supplied mask and only replace the native red hue.
ENTITY_FRAGMENT = """#version 330

#moj_import <minecraft:dynamictransforms.glsl>
#moj_import <minecraft:fog.glsl>

uniform sampler2D Sampler0;

in vec2 texCoord0;
in float sphericalVertexDistance;
in float cylindricalVertexDistance;
in vec4 lightMapColor;
in vec4 overlayColor;
#ifdef PER_FACE_LIGHTING
in vec4 vertexPerFaceColorBack;
in vec4 vertexPerFaceColorFront;
#else
in vec4 vertexColor;
#endif

out vec4 fragColor;

vec4 shade_surface(vec4 material) {
#ifdef PER_FACE_LIGHTING
    vec4 illumination = gl_FrontFacing ? vertexPerFaceColorFront : vertexPerFaceColorBack;
#else
    vec4 illumination = vertexColor;
#endif
    return material * (illumination * ColorModulator);
}

#ifndef NO_OVERLAY
vec3 shade_overlay(vec3 shaded, vec4 overlay) {
    const vec4 vanillaHurt = vec4(1.0, 0.0, 0.0, 178.0 / 255.0);
    const vec3 violet = vec3(0.71, 0.43, 0.95);
    bool hurt = all(lessThan(abs(overlay - vanillaHurt), vec4(0.002)));
    vec3 tint = hurt ? violet : overlay.rgb;
    return mix(tint, shaded, overlay.a);
}
#endif

void main() {
    vec4 material = texture(Sampler0, texCoord0);
#ifdef ALPHA_CUTOUT
    if (material.a < ALPHA_CUTOUT) {
        discard;
    }
#endif
    vec4 shaded = shade_surface(material);
#ifndef NO_OVERLAY
    shaded.rgb = shade_overlay(shaded.rgb, overlayColor);
#endif
#ifndef EMISSIVE
    shaded *= lightMapColor;
#endif
    fragColor = apply_fog(shaded, sphericalVertexDistance, cylindricalVertexDistance,
                          FogEnvironmentalStart, FogEnvironmentalEnd,
                          FogRenderDistanceStart, FogRenderDistanceEnd, FogColor);
}
"""


def rgba_png(width, height, pixels):
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    stride = width * 4
    rows = b"".join(b"\0" + pixels[start:start + stride] for start in range(0, len(pixels), stride))
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")


def precipitation(flakes):
    width, height = 64, 256
    rgb = (172, 232, 255) if flakes else (94, 206, 181)
    pixels = bytearray(bytes((*rgb, 0)) * (width * height))
    rng = random.Random(103 if flakes else 79)

    def draw(x, y, opacity):
        index = ((y % height) * width + x % width) * 4 + 3
        pixels[index] = max(pixels[index], opacity)

    if flakes:
        for dot in range(78):
            x, y = rng.randrange(width), rng.randrange(height)
            draw(x, y, rng.randint(147, 255))
            if dot % 6 == 0:
                for across, down in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    draw(x + across, y + down, rng.randint(80, 152))
    else:
        for _ in range(42):
            x, y = rng.randrange(width), rng.randrange(height)
            length, opacity = rng.randint(5, 14), rng.randint(95, 206)
            for step in range(length):
                fade = 0.15 + 0.85 * math.sin(math.pi * (step + .5) / length)
                draw(x, y + step, round(opacity * fade))
    return rgba_png(width, height, pixels)


def blend(start, end, ratio):
    return tuple(round(low + (high - low) * ratio) for low, high in zip(start, end))


def water_pixel(u, v, phase):
    first = math.sin(math.tau * (u + 2 * v) + .7 * math.sin(math.tau * u) - phase)
    second = math.cos(math.tau * (2 * u - v) + phase)
    brightness = .5 + .27 * first + .18 * second
    return (*blend((62, 158, 88), (160, 251, 158), brightness), 180)


def lava_pixel(u, v, phase):
    curl = math.sin(math.tau * (2 * u + v) - phase)
    cells = math.cos(math.tau * (u - 2 * v) + .9 * curl + phase)
    heat = .5 + .24 * curl + .24 * cells
    if heat < .65:
        color = blend((113, 28, 67), (239, 99, 130), heat / .65)
    else:
        color = blend((239, 99, 130), (255, 208, 124), (heat - .65) / .35)
    return (*color, 255)


def liquid_sprite(shade, size, frames, flowing=False):
    pixels = bytearray()
    for frame in range(frames):
        progress = frame / frames
        phase = math.tau * progress
        for y in range(size):
            v = y / size - progress if flowing else y / size
            for x in range(size):
                pixels.extend(shade(x / size, v, phase))
    return rgba_png(size, size * frames, pixels)


def texture_path(name):
    return f"{NAMESPACE}/textures/{name}.png"


def fluid_entries(fluid, shade, still_frames, flow_frames, flow_time):
    textures = {}
    for mode, size, frames, frame_time in (("still", 16, still_frames, 2), ("flow", 32, flow_frames, flow_time)):
        name = texture_path(f"block/{fluid}_{mode}")
        textures[name] = liquid_sprite(shade, size, frames, flowing=mode == "flow")
        textures[f"{name}.mcmeta"] = json.dumps({"animation": {"frametime": frame_time}}) + "\n"
    return textures


def build_material_packs(destination):
    """Write independent format-75.0 packs and return their paths by module ID."""
    water = fluid_entries("water", water_pixel, 32, 32, 1)
    water[texture_path("block/water_overlay")] = liquid_sprite(water_pixel, 16, 1)
    content = {
        "hit-color": {f"{NAMESPACE}/shaders/core/entity.fsh": ENTITY_FRAGMENT},
        "weather-color": {
            texture_path("environment/rain"): precipitation(flakes=False),
            texture_path("environment/snow"): precipitation(flakes=True),
        },
        "water-color": water,
        "lava-color": fluid_entries("lava", lava_pixel, 20, 16, 3),
    }
    destination.mkdir(parents=True, exist_ok=True)
    paths = {}
    for module, (title, description) in MATERIAL_PACKS.items():
        path = destination / f"RIMVISUALS-{title}-1.21.11.zip"
        meta = {"pack": {"description": f"RIMVISUALS · {description}", "min_format": RANGE, "max_format": RANGE}}
        with ZipFile(path, "w") as archive:
            for name, data in sorted({"pack.mcmeta": json.dumps(meta) + "\n", **content[module]}.items()):
                archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
        paths[module] = path
    return paths
