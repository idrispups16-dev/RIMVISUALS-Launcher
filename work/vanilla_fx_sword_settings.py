"""Sword Trail presets and the particle arguments captured at each strike."""

import json
import math


SWORD_TUNING_NAME = "Sword Trails"
SWORD_PRESET = (112212, (
    ("palette", "Цвет", ("Розовый", "Мятный", "Ледяной", "Золотой", "Сиреневый")),
    ("width", "Ширина дуги", ("Узкая", "Обычная", "Широкая")),
    ("reach", "Дальность дуги", ("1,10 блока", "1,48 блока", "1,95 блока")),
    ("timing", "Интервал между кадрами", ("1 тик", "2 тика", "3 тика")),
    ("strength", "Интенсивность частиц", ("Мягкая", "Обычная", "Выраженная")),
))
SWORD_STORAGE = "rimvisuals:sword_fx"

SWEEP_ANGLES = tuple(math.radians(angle) for angle in range(-59, 60, 10))
WIDTHS = (.72, 1., 1.28)
REACHES = (1.10, 1.48, 1.95)
STRENGTHS = (.65, 1., 1.4)
PALETTES = (None, 0x75DCC7, 0x9BC2EF, 0xF9BF63, 0xB68EF6)


def arc_geometry(width, reach):
    points = {}
    for index, theta in enumerate(SWEEP_ANGLES):
        points[f"x{index}"] = round(width * reach * math.sin(theta), 3)
        points[f"z{index}"] = round(reach * math.cos(theta), 3)
    return points


def arc_colors(palette):
    base = tuple((palette >> shift & 0xFF) / 255 for shift in (16, 8, 0)) if palette is not None else ()
    colors = {}
    for index, _ in enumerate(SWEEP_ANGLES):
        if base:
            weight = .21 * index / (len(SWEEP_ANGLES) - 1)
            values = tuple(channel + (1 - channel) * weight for channel in base)
        else:
            values = (1., .24 + index * .019, .37 + index * .025)
        colors[f"color{index}"] = [round(value, 3) for value in values]
    return colors


def arc_sizes(strength):
    return {f"size{index}": round((.71 + index * .022) * strength, 3)
            for index, _ in enumerate(SWEEP_ANGLES)}


def compact(value):
    return json.dumps(value, separators=(",", ":"))


def build_sword_settings(pack):
    default = arc_geometry(WIDTHS[1], REACHES[1]) | arc_colors(PALETTES[0]) | arc_sizes(STRENGTHS[1])
    pack.function("tune/sword_material",
                  f"data modify storage {SWORD_STORAGE} arc set value {compact(default)}",
                  "scoreboard players set #sword_step rv.var 1",
                  "execute if score #timing rv.var matches 2..3 run scoreboard players operation #sword_step rv.var = #timing rv.var",
                  *(f"execute if score #width rv.var matches {width_index} if score #reach rv.var matches {reach_index} run "
                    f"data merge storage {SWORD_STORAGE} {compact({'arc': arc_geometry(width, reach)})}"
                    for width_index, width in enumerate(WIDTHS, 1)
                    for reach_index, reach in enumerate(REACHES, 1) if (width_index, reach_index) != (2, 2)),
                  *(f"execute if score #palette rv.var matches {index} run "
                    f"data merge storage {SWORD_STORAGE} {compact({'arc': arc_colors(color)})}"
                    for index, color in enumerate(PALETTES[1:], 2)),
                  *(f"execute if score #strength rv.var matches {index} run "
                    f"data merge storage {SWORD_STORAGE} {compact({'arc': arc_sizes(strength)})}"
                    for index, strength in enumerate(STRENGTHS, 1) if index != 2))

    for frame in range(4):
        pack.function(f"combat_more/sword_arc_{frame}", *(
            f"$particle minecraft:dust{{color:$(color{index}),scale:$(size{index})}} "
            f"^$(x{index}) ^{1.30 - index * .038:.3f} ^$(z{index}) 0 0 0 0 1 force @s"
            for index in range(frame * 3, frame * 3 + 3)
        ))
