"""Respawn Anchor accent colors, display scales, and bounded animation timing."""

import math


ANCHOR_TUNING_NAME = "Anchor Fade / Scale"
ANCHOR_PRESET = (1122, (
    ("palette", "Цвет частиц", ("Сиреневый", "Мятный", "Ледяной", "Розовый", "Золотой")),
    ("scale", "Масштаб копии", ("75%", "100%", "125%")),
    ("timing", "Скорость затухания", ("Быстро", "Обычно", "Медленно")),
))
ANCHOR_COLORS = (0xC36CFF, 0x75DCC7, 0x9BC2EF, 0xFF7296, 0xF9BF63)
ANCHOR_SCALES = (.75, 1., 1.25)
ANCHOR_INTERVALS = (1, 2, 4)
ANCHOR_STORAGE = "rimvisuals:anchor_fx"


def build_anchor_settings(pack, viewers, argb):
    pack.function("tune/anchor_material",
                  "scoreboard players set #anchor_palette rv.var 1",
                  "scoreboard players set #anchor_scale rv.var 2",
                  "scoreboard players set #anchor_timing rv.var 2",
                  "execute if score #palette rv.var matches 1..5 run scoreboard players operation #anchor_palette rv.var = #palette rv.var",
                  "execute if score #scale rv.var matches 1..3 run scoreboard players operation #anchor_scale rv.var = #scale rv.var",
                  "execute if score #timing rv.var matches 1..3 run scoreboard players operation #anchor_timing rv.var = #timing rv.var")
    pack.function("crystal_anchor/capture_style",
                  "scoreboard players set @s rv.anc_color 1",
                  "scoreboard players set @s rv.anc_time 2",
                  "execute if score #anchor_palette rv.var matches 1..5 run scoreboard players operation @s rv.anc_color = #anchor_palette rv.var",
                  "execute if score #anchor_timing rv.var matches 1..3 run scoreboard players operation @s rv.anc_time = #anchor_timing rv.var")
    pack.function("crystal_anchor/capture_scale",
                  "scoreboard players set @s rv.anc_scale 2",
                  "execute if score #anchor_scale rv.var matches 1..3 run scoreboard players operation @s rv.anc_scale = #anchor_scale rv.var")

    for keyframe, original_scale in enumerate((.94, .78, .46, .16)):
        transformations = []
        for size, multiplier in enumerate(ANCHOR_SCALES, 1):
            scale = round(original_scale * multiplier, 4)
            offset = -scale / 2
            transform = (f"{{translation:[{offset}f,{offset}f,{offset}f],left_rotation:[0f,0f,0f,1f],"
                         f"scale:[{scale}f,{scale}f,{scale}f],right_rotation:[0f,0f,0f,1f]}}")
            for speed, interval in enumerate(ANCHOR_INTERVALS, 1) if keyframe else ((0, 0),):
                guard = f" if score @s rv.anc_time matches {speed}" if keyframe else ""
                transformations.append(
                    f"execute if score @s rv.anc_scale matches {size}{guard} run data merge entity @s "
                    f"{{start_interpolation:0,interpolation_duration:{interval},transformation:{transform}}}"
                )
        pack.function(f"crystal_anchor/ghost_scale_{keyframe}", *transformations)

    for name, frames in (
        ("anchor_pulse", ((0, .51, 190, .58), (2, .62, 128, .62), (4, .70, 56, .66))),
        ("ghost_pulse", ((0, .60, 208, .19), (2, .75, 151, .13), (4, .91, 99, .06), (6, 1.03, 48, -.04))),
    ):
        for frame, (phase, radius, opacity, height) in enumerate(frames):
            path = f"crystal_anchor/{name}_{frame}"
            pack.function(path,
                          f"data modify storage {ANCHOR_STORAGE} argb set value {argb(opacity, ANCHOR_COLORS[0])}",
                          *(f"execute if score @s rv.anc_color matches {slot} run data modify storage {ANCHOR_STORAGE} argb set value {argb(opacity, color)}"
                            for slot, color in enumerate(ANCHOR_COLORS[1:], 2)),
                          f"function rimvisuals:{path}_particles with storage {ANCHOR_STORAGE}")
            pack.function(f"{path}_particles", *(
                f"$particle minecraft:entity_effect{{color:$(argb)}} ~{radius * math.cos(theta):.3f} ~{height} ~{radius * math.sin(theta):.3f} "
                f".04 .05 .04 .005 2 normal {viewers}"
                for theta in (math.tau * index / 8 + phase * .14 for index in range(8))
            ))
