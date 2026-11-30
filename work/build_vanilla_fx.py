"""Build an original vanilla data pack and resource pack for Java 1.21.11."""

import argparse
import json
import math
from pathlib import Path
import struct
import zipfile
import zlib

from vanilla_fx_combat import build_combat
from vanilla_fx_combat_more import build_extra_combat, extra_combat_objectives
from vanilla_fx_controls import CONFIG_SLOTS, MODELS, build_controls
from vanilla_fx_crystal_anchor import build_crystal_anchor, crystal_anchor_objectives
from vanilla_fx_events import build_visual_events
from vanilla_fx_friends import build_friends, friend_objectives
from vanilla_fx_hand_finish import hand_finish_pack
from vanilla_fx_hand_lighting import hand_lighting_pack
from vanilla_fx_hitbox import build_hitbox, outline_objectives
from vanilla_fx_items import build_item_effects, item_effect_objectives
from vanilla_fx_inventory import build_inventory_wire
from vanilla_fx_hud import build_hud
from vanilla_fx_kills import build_kill_cache, kill_tag
from vanilla_fx_lighting import lighting_packs
from vanilla_fx_markers import build_markers, marker_objectives
from vanilla_fx_materials import build_material_packs
from vanilla_fx_player_hud import build_player_hud, player_hud_objectives
from vanilla_fx_steps import build_footprint_models, build_footprints, footprint_objectives
from vanilla_fx_tuning import PRESETS, build_tuning, tuning_objectives
from vanilla_fx_tune_wire import build_tune_wire, write_tuning_schema
from vanilla_fx_target_wire import build_target_wire
from vanilla_fx_utilities import build_utilities, utility_objectives
from vanilla_fx_view_presets import build_view_preset_packs
from vanilla_fx_warden import build_warden_models, build_warden_scene
from vanilla_fx_water_fog import water_fog_pack
from vanilla_fx_winter import build_winter
from vanilla_fx_world import build_world_visuals

OUTPUT = Path("outputs/RIMVISUALS-Vanilla")
NS = "rimvisuals"
ITEM = "minecraft:paper"
PALETTE = {
    "cream": (236, 232, 222), "fur": (213, 208, 197), "fur_shadow": (177, 174, 165),
    "ear": (198, 144, 142), "nose": (143, 111, 110), "eye": (41, 44, 46),
    "coat": (26, 31, 36), "fold": (38, 45, 52), "dark": (15, 18, 21),
    "bone": (189, 184, 169), "brown": (93, 68, 51),
    "steel": (157, 169, 176), "edge": (209, 217, 220), "belt": (114, 91, 70),
    "teal": (68, 177, 173), "teal_shadow": (44, 100, 101), "rabbit_gray": (171, 174, 173),
    "oak": (156, 103, 63), "oak_shadow": (106, 64, 42), "skin": (237, 191, 162),
    "ink": (34, 36, 52), "plum": (96, 60, 111), "ribbon": (222, 184, 214),
}


class Pack:
    def __init__(self, filename, version, description):
        self.filename = filename
        self.entries = {}
        self.json("pack.mcmeta", {"pack": {
            "description": description, "min_format": version, "max_format": version,
        }})

    def json(self, name, value):
        self.entries[name] = json.dumps(value, ensure_ascii=False, indent=2) + "\n"

    def function(self, name, *lines):
        self.entries[f"data/{NS}/function/{name}.mcfunction"] = "\n".join(lines) + "\n"

    def write(self, destination=OUTPUT):
        with zipfile.ZipFile(destination / self.filename, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, data in sorted(self.entries.items()):
                archive.writestr(name, data)
        return destination / self.filename


def png_texture(color, salt):
    pixels = bytearray()
    for y in range(16):
        pixels.append(0)
        for x in range(16):
            variation = (x * 13 + y * 7 + x * y + salt * 5) % 13 - 6
            pixels += bytes(max(0, min(255, channel + variation)) for channel in color)
    return png_image(pixels, 2)


def png_image(pixels, color_type):
    def block(tag, content):
        return struct.pack(">I", len(content)) + tag + content + struct.pack(">I", zlib.crc32(tag + content))

    header = struct.pack(">IIBBBBB", 16, 16, 8, color_type, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + block(b"IHDR", header) + block(b"IDAT", zlib.compress(pixels)) + block(b"IEND", b"")


def cuboid(start, end, surface, **sides):
    return {
        "from": start,
        "to": end,
        "faces": {side: {"texture": "#" + sides.get(side, surface), "uv": [0, 0, 16, 16]}
                  for side in ("north", "south", "east", "west", "up", "down")},
    }


def make_model(pack, name, elements):
    pack.json(f"assets/{NS}/items/{name}.json", {
        "model": {"type": "minecraft:model", "model": f"{NS}:item/{name}"},
    })
    pack.json(f"assets/{NS}/models/item/{name}.json", {
        "ambientocclusion": False,
        "textures": {key: f"{NS}:item/{key}" for key in PALETTE},
        "elements": elements,
    })


def rabbit_model(pose):
    offset = 1 if pose == "stride" else 0
    pieces = [
        cuboid([4.3, 6, 4.7], [11.7, 15.2, 11.6], "rabbit_gray"),
        cuboid([5.3, 8, 11.58], [10.7, 14.0, 12.05], "cream"),
        cuboid([3.6, 14.7, 4.25], [12.4, 21.3, 12.5], "cream", down="fur"),
        cuboid([5.8, 15.55, 12.4], [10.2, 17.7, 13.5], "fur"),
        cuboid([7.2, 16.9, 13.48], [8.8, 17.7, 13.75], "nose"),
        cuboid([4.85, 18.5, 12.45], [6.5, 19.78, 12.65], "teal_shadow"),
        cuboid([9.5, 18.5, 12.45], [11.15, 19.78, 12.65], "teal_shadow"),
        cuboid([4.35, 20.9, 6.0], [6.5, 30.0 + offset, 9.1], "cream", down="fur"),
        cuboid([9.5, 20.9, 6.0], [11.65, 30.0 - offset, 9.1], "cream", down="fur"),
        cuboid([4.72, 22.0, 9.07], [6.13, 29.1 + offset, 9.23], "ear"),
        cuboid([9.87, 22.0, 9.07], [11.28, 29.1 - offset, 9.23], "ear"),
        cuboid([2.8, 7.45 + offset, 5.2], [4.5, 13.65, 9.5 + offset], "cream", down="fur"),
        cuboid([11.5, 7.45, 5.2 + offset], [13.2, 13.65, 9.5], "cream", down="fur"),
        cuboid([4.5, 2.2 + offset, 5.5], [7.55, 6.4, 10.1 + offset], "fur"),
        cuboid([8.45, 2.2, 5.5 + offset], [11.5, 6.4, 10.1], "fur"),
        cuboid([4.25, 0.0 + offset, 7.0], [7.75, 2.75 + offset, 12.0 + offset], "cream"),
        cuboid([8.25, 0.0, 7.0 - offset], [11.75, 2.75, 12.0 - offset], "cream"),
        cuboid([6.65, 6.1, 2.7], [9.35, 8.6, 4.75], "cream"),
    ]
    return pieces


def humanoid_model(name, stride):
    step = 1 if stride else 0
    if name == "sahur":
        return [
            cuboid([4, 5, 4], [12, 25.5, 12], "oak", north="oak_shadow"),
            cuboid([5, 24.9, 5], [11, 28.5, 11], "oak", up="belt"),
            cuboid([5, 20, 11.9], [7.25, 22.15, 12.35], "cream"),
            cuboid([8.8, 20, 11.9], [11, 22.15, 12.35], "cream"),
            cuboid([5.6, 20.45, 12.28], [6.85, 21.75, 12.55], "eye"),
            cuboid([9.2, 20.45, 12.28], [10.45, 21.75, 12.55], "eye"),
            cuboid([6, 15.8, 11.9], [10.1, 17.1, 12.4], "oak_shadow"),
            cuboid([2, 8+step, 5], [4.1, 16+step, 9], "oak_shadow"),
            cuboid([11.9, 8-step, 5], [14, 16-step, 9], "oak_shadow"),
            cuboid([4.6, 0, 5], [7.5, 5.5+step, 10+step], "oak_shadow"),
            cuboid([8.5, 0, 5-step], [11.4, 5.5-step, 10-step], "oak_shadow"),
        ]
    singer = name == "miku"
    hair, outfit, trim = ("teal", "ink", "teal_shadow") if singer else ("plum", "plum", "ribbon")
    head = [cuboid([4.4, 19, 4.5], [11.6, 26, 11.5], "skin"),
            cuboid([4.0, 25, 4.15], [12, 27.35, 12.1], hair),
            cuboid([4.0, 20, 4.15], [12, 25.5, 6], hair),
            cuboid([4.0, 23.15, 10.65], [8.15, 25.7, 12.05], hair),
            cuboid([5.15, 21.3, 11.45], [6.65, 22.45, 11.8], "ink"),
            cuboid([9.35, 21.3, 11.45], [10.85, 22.45, 11.8], "ink")]
    if singer:
        head.extend((cuboid([1.0, 11+step, 3.5], [3.7, 24.5, 7], hair),
                     cuboid([12.3, 11-step, 3.5], [15.0, 24.5, 7], hair)))
    else:
        head.extend((cuboid([3.7, 17.5, 5], [5.2, 25, 8], hair),
                     cuboid([11, 18.5, 4.8], [12.4, 25.5, 9], hair),
                     cuboid([10.4, 24.2, 10.8], [12.8, 25.8, 12.1], trim)))
    return head + [
        cuboid([4.7, 10.45, 5.25], [11.3, 19.05, 10.6], outfit),
        cuboid([7.25, 13.4, 10.55], [8.75, 18.9, 10.95], trim),
        cuboid([3.9, 8.4, 4.65], [12.1, 11.4, 11.1], outfit, down=trim),
        cuboid([2.4, 10.4+step, 5.8], [4.8, 18.05+step, 9.45], "skin", up=outfit),
        cuboid([11.2, 10.4-step, 5.8], [13.6, 18.05-step, 9.45], "skin", up=outfit),
        cuboid([4.65, 0, 5.45], [7.65, 9.15, 10.05+step], "ink"),
        cuboid([8.35, 0, 5.45-step], [11.35, 9.15, 10.05-step], "ink"),
    ]


def reaper_model():
    return [
        cuboid([3.30, .2, 4.6], [12.7, 10, 11.3], "coat", north="dark"),
        cuboid([2.35, .85, 3.95], [4.1, 16, 10.9], "dark"),
        cuboid([11.9, 1.7, 4.5], [13.8, 16, 10.9], "fold"),
        cuboid([4.0, 9.4, 5.0], [12.0, 19.0, 10.7], "fold", up="coat"),
        cuboid([3.5, 9.2, 4.8], [12.5, 10.45, 11.05], "belt"),
        cuboid([7.05, 9.1, 11.0], [8.95, 10.55, 11.37], "bone"),
        cuboid([3.4, 18.3, 3.75], [12.6, 27.9, 11.8], "coat", north="dark"),
        cuboid([4.8, 27.6, 4.7], [11.2, 30.2, 10.2], "fold"),
        cuboid([4.15, 19.65, 11.74], [11.85, 26.8, 12.25], "dark"),
        cuboid([5.2, 21.3, 12.16], [10.8, 25.7, 12.49], "bone"),
        cuboid([6.35, 20.65, 12.18], [9.65, 22.15, 12.55], "bone"),
        cuboid([5.76, 23.57, 12.46], [7.51, 24.74, 12.71], "dark"),
        cuboid([8.48, 23.57, 12.46], [10.23, 24.74, 12.71], "dark"),
        cuboid([1.25, 8.5, 5.5], [4.2, 17.7, 10.25], "coat"),
        cuboid([11.65, 12.2, 7.7], [15.15, 16.8, 12.75], "fold"),
        cuboid([13.80, 11.95, 12.7], [15.45, 14.85, 14.25], "bone"),
    ]


def scythe_model():
    return [
        cuboid([7.5,-6,7.5], [8.55,25.0,8.55], "brown"),
        cuboid([7.45,21.3,7.25], [9.0,25.5,8.85], "steel"),
        cuboid([8.0,23.4,7.3], [12.7,26.7,8.5], "steel"),
        cuboid([11.8,23.0,7.3], [16.2,25.9,8.5], "edge"),
        cuboid([15.1,21.2,7.3], [19.25,24.5,8.5], "steel"),
        cuboid([18.2,19.15,7.3], [22.25,22.8,8.45], "edge"),
        cuboid([21.1,17.1,7.4], [23.5,21.1,8.4], "steel"),
        cuboid([22.4,14.6,7.55], [23.9,18.9,8.25], "edge"),
    ]


def phantom_model():
    return [
        cuboid([5.0, 7.8, 4.95], [10.9, 20.5, 11.0], "ink"),
        cuboid([4.2, 17.8, 4.4], [11.8, 24.6, 11.6], "plum"),
        cuboid([5.1, 18.75, 11.55], [10.9, 23.6, 12.3], "dark"),
        cuboid([5.9, 20.25, 12.25], [7.45, 21.24, 12.45], "ribbon"),
        cuboid([8.55, 20.25, 12.25], [10.1, 21.24, 12.45], "ribbon"),
        cuboid([2.05, 12.35, 5.2], [4.85, 19.3, 10.8], "plum"),
        cuboid([11.05, 13.0, 5.5], [14.15, 19.8, 11.5], "plum"),
        cuboid([5.35, 4.75, 5.65], [8.1, 8.04, 9.6], "plum"),
        cuboid([8.65, 2.75, 5.05], [10.7, 8.08, 10.35], "plum"),
        cuboid([2.3, 9.35, 6.15], [3.8, 11, 7.65], "ribbon"),
        cuboid([12.5, 10.8, 9.4], [14.5, 12.8, 11.4], "ribbon"),
    ]


def hat_model():
    return [
        cuboid([.5, 7.7, 4.4], [15.5, 8.5, 11.6], "oak", down="oak_shadow"),
        cuboid([4.4, 7.7, .5], [11.6, 8.5, 15.5], "oak", down="oak_shadow"),
        cuboid([2.15, 8.45, 2.15], [13.85, 9.35, 13.85], "belt"),
        cuboid([3.65, 9.3, 3.65], [12.35, 10.33, 12.35], "oak"),
        cuboid([5.15, 10.25, 5.15], [10.85, 11.25, 10.85], "oak", up="ribbon"),
        cuboid([6.55, 11.15, 6.55], [9.45, 12.14, 9.45], "oak"),
    ]


def totem_echo_models(pack):
    glyph = (
        "......hhh.......", ".....hgggh......", ".....gwgwh......", ".....hgggh......",
        "......hhh.......", "...g..hgh..g....", "..ghh.hhg.hhg...", "..hgggggggghh...",
        "...ghgghgghg....", "....hggcggh.....", ".....hcwch......", ".....hgggh......",
        ".....gh.hh......", ".....hg.gh......", ".....hh.hh......", "................",
    )
    colors = {'h':(188,119,47),'g':(243,192,99),'c':(142,225,181),'w':(237,251,208)}
    bayer = ((0,8,2,10),(12,4,14,6),(3,11,1,9),(15,7,13,5))
    for stage, coverage in enumerate((12, 8, 4, 1), 1):
        name = f'totem_echo_{stage}'
        pixels = bytearray()
        for y, row in enumerate(glyph):
            pixels.append(0)
            for x, symbol in enumerate(row):
                visible = symbol in colors and bayer[y % 4][x % 4] < coverage
                pixels.extend((*colors.get(symbol, (0,0,0)), 255 if visible else 0))
        pack.entries[f'assets/{NS}/textures/item/{name}.png'] = png_image(pixels, 6)
        pack.json(f'assets/{NS}/items/{name}.json', {'model':{'type':'minecraft:model','model':f'{NS}:item/{name}'}})
        pack.json(f'assets/{NS}/models/item/{name}.json', {'parent':'minecraft:item/generated', 'textures':{'layer0': f'{NS}:item/{name}'}})


def models():
    pack = Pack("RIMVISUALS-Models-1.21.11.zip", [75, 0], "RIMVISUALS · модели игроков и фигуры Kill Effect")
    for index, (name, color) in enumerate(PALETTE.items()):
        pack.entries[f"assets/{NS}/textures/item/{name}.png"] = png_texture(color, index)
    for model, _ in MODELS:
        for pose in ("idle", "stride"):
            elements = rabbit_model(pose) if model == "rabbit" else humanoid_model(model, pose == "stride")
            make_model(pack, f"{model}_{pose}", elements)
    make_model(pack, "reaper", reaper_model())
    make_model(pack, "scythe", scythe_model())
    make_model(pack, "phantom", phantom_model())
    build_warden_models(pack, cuboid, make_model)
    make_model(pack, "china_hat", hat_model())
    totem_echo_models(pack)
    build_footprint_models(pack, png_image)
    return pack


def crosshair_assets():
    pack = Pack('RIMVISUALS-Crosshair-1.21.11.zip', [75, 0], 'Скрывает штатную мушку для оверлея RIMVISUALS')
    pack.entries['assets/minecraft/textures/gui/sprites/hud/crosshair.png'] = png_image(bytes(16 * 65), 6)
    return pack


def number(value):
    return f"{value:.4f}".rstrip("0").rstrip(".") if abs(value) > .00005 else "0"


def paint_ring(radius, hue, size, count):
    dust = f"minecraft:dust{{color:[{','.join(map(number, hue))}],scale:{number(size)}}}"
    for index in range(count):
        theta = math.tau * index / count
        x, z = number(radius * math.cos(theta)), number(radius * math.sin(theta))
        yield f"particle {dust} ~{x} ~0.025 ~{z} 0 0 0 0 1 force @a[distance=..40]"


def display_item(model):
    return f'{{id:"{ITEM}",count:1,components:{{"minecraft:item_model":"{NS}:{model}"}}}}'


def transform(scale, translation, angle=0.0):
    radians = math.radians(angle) / 2
    y = ",".join(number(value) + "f" for value in translation)
    spin = f"0f,0f,{number(math.sin(radians))}f,{number(math.cos(radians))}f"
    uniform = ",".join([number(scale) + "f"] * 3)
    # Item displays draw items with a built-in half-turn around Y.
    return f"{{translation:[{y}],left_rotation:[{spin}],scale:[{uniform}],right_rotation:[0f,1f,0f,0f]}}"


def jump_functions(pack):
    pack.function("jump/start", "scoreboard players set #jump_palette rv.var 1",
                  "execute if score @s rv.palette matches 1..3 run scoreboard players operation #jump_palette rv.var = @s rv.palette",
                  "execute positioned ~ ~-0.19 ~ summon minecraft:marker run function rimvisuals:jump/init")
    pack.function("jump/init", "tag @s add rv.jump", "scoreboard players set @s rv.age 0",
                  "scoreboard players operation @s rv.palette = #jump_palette rv.var",
                  "scoreboard players add #jumps rv.var 1", "function rimvisuals:jump/wave_0")
    stages = [(0, .34, 1.0, 18), (3, .73, .90, 22), (6, 1.12, .73, 24), (9, 1.48, .57, 24), (12, 1.73, .45, 20), (15, 1.93, .31, 16)]
    ticks = ["scoreboard players add @s rv.age 1"]
    for index, (tick, radius, size, points) in enumerate(stages):
        base_colors = ((.56,.89,.82), (.99,.37,.16), (.64,.47,.94))
        pack.function(f"jump/wave_{index}", *(f"execute if score @s rv.palette matches {slot} run function rimvisuals:jump/{slot}_{index}" for slot in range(1, 4)))
        for slot, base in enumerate(base_colors, 1):
            fade = index / len(stages) * .55
            color = tuple(value + (1 - value) * fade for value in base)
            pack.function(f"jump/{slot}_{index}", *paint_ring(radius, color, size, points))
        if tick:
            ticks.append(f"execute if score @s rv.age matches {tick} run function rimvisuals:jump/wave_{index}")
    pack.function("jump/tick", *ticks, "execute if score @s rv.age matches 17.. run kill @s")


def reaper_functions(pack):
    pack.json("data/rimvisuals/tags/damage_type/melee.json", {"values": ["minecraft:player_attack", "minecraft:mace_smash"]})
    for name, melee, action in (("kill", False, "start"), ("kill_melee", True, "aimed")):
        conditions = {"killing_blow": {"tags": [{"id": "rimvisuals:melee", "expected": melee}]},
                      "entity": [{"condition": "minecraft:inverted", "term": kill_tag("rv.kill_cache")}]}
        pack.json(f"data/rimvisuals/advancement/{name}.json", {
            "criteria": {"kill": {"trigger": "minecraft:player_killed_entity", "conditions": conditions}},
            "rewards": {"function": f"rimvisuals:reaper/{name}_event"},
        })
        pack.function(f"reaper/{name}_event", f"advancement revoke @s only rimvisuals:{name}",
                      "execute if entity @s[tag=rv.no_kill] run return 0",
                      "scoreboard players add #kills rv.var 1",
                      f"execute at @s run function rimvisuals:reaper/{action}")

    # The reward only receives the killer. Keep the last aimed-at living target's
    # position for up to three ticks and consume it on a confirmed melee kill.
    pack.json("data/rimvisuals/predicate/aim_candidate.json", {
        "condition": "minecraft:entity_properties", "entity": "this", "predicate": {
            "type_specific": {"type": "minecraft:player", "looking_at": {"nbt": '{Tags:["rv.aim_candidate"]}'}}
        },
    })
    pack.function("reaper/watch", "tag @s add rv.watch_source", "scoreboard players set #aim_found rv.var 0",
                  "execute as @e[distance=0.10..4.8,type=!minecraft:marker,type=!minecraft:item_display,type=!minecraft:item,sort=nearest,limit=10] if data entity @s Health at @s unless score #aim_found rv.var matches 1 run function rimvisuals:reaper/look_at",
                  "execute if score #clock rv.var matches 0 if entity @s[tag=rv.health_visible] if score #aim_found rv.var matches 0 run function rimvisuals:world/health_clear",
                  "tag @s remove rv.watch_source")
    pack.function("reaper/look_at", "tag @s add rv.aim_candidate",
                  "execute as @a[tag=rv.watch_source,predicate=rimvisuals:aim_candidate,limit=1] run function rimvisuals:reaper/remember",
                  "execute if score #clock rv.var matches 0 if score #aim_found rv.var matches 1 if entity @a[tag=rv.watch_source,tag=rv.health_on,limit=1] run function rimvisuals:world/health_read",
                  "execute if score #aim_found rv.var matches 1 as @a[tag=rv.watch_source,tag=rv.target_on,limit=1] run function rimvisuals:world/target_ring",
                  "execute if score #aim_found rv.var matches 1 if score #clock rv.var matches 0 if entity @a[tag=rv.watch_source,tag=rv.hitbox_on,limit=1] run function rimvisuals:hitbox/render",
                  "execute if score #aim_found rv.var matches 1 if score #clock rv.var matches 0 if entity @a[tag=rv.watch_source,tag=rv.fx_link,tag=rv.outline_on,limit=1] run function rimvisuals:hitbox/outline",
                  "execute if score #aim_found rv.var matches 1 if score #clock rv.var matches 0 run function rimvisuals:world/aim_silhouette",
                  "tag @s remove rv.aim_candidate")
    pack.function("reaper/remember", "scoreboard players set #aim_found rv.var 1",
                  "execute if entity @s[tag=rv.no_kill] run return 1",
                  "execute unless score @s rv.id matches 1.. run function rimvisuals:player/id",
                  "scoreboard players operation #owner rv.id = @s rv.id",
                  "scoreboard players set #aim_updated rv.var 0",
                  "execute as @e[type=minecraft:marker,tag=rv.aim,distance=..8] if score @s rv.id = #owner rv.id if score #aim_updated rv.var matches 0 run function rimvisuals:reaper/update_aim",
                  "execute unless score #aim_updated rv.var matches 1 run execute summon minecraft:marker run function rimvisuals:reaper/aim_marker")
    pack.function("reaper/aim_marker", "tag @s add rv.aim", "scoreboard players operation @s rv.id = #owner rv.id",
                  "scoreboard players set @s rv.age 0")
    pack.function("reaper/update_aim", "scoreboard players set #aim_updated rv.var 1",
                  "scoreboard players set @s rv.age 0", "tp @s ~ ~ ~")
    pack.function("reaper/aimed", "execute unless score @s rv.id matches 1.. run return run function rimvisuals:reaper/start",
                  "scoreboard players operation #owner rv.id = @s rv.id",
                  "scoreboard players set #aim_used rv.var 0", "tag @s add rv.kill_origin",
                  "execute as @e[type=minecraft:marker,tag=rv.aim,distance=..6,sort=nearest] if score @s rv.id = #owner rv.id if score #aim_used rv.var matches 0 at @s run function rimvisuals:reaper/use_aim",
                  "tag @s remove rv.kill_origin",
                  "execute if score #aim_used rv.var matches 0 run function rimvisuals:reaper/start")
    pack.function("reaper/use_aim", "scoreboard players set #aim_used rv.var 1",
                  "execute as @e[tag=rv.kill_origin,distance=..6,limit=1] facing entity @s feet rotated ~ 0 run function rimvisuals:reaper/place",
                  "kill @s")
    pack.function("reaper/start",
                  "execute rotated ~ 0 positioned ^ ^ ^2.7 facing entity @s feet rotated ~ 0 run function rimvisuals:reaper/place")
    pack.function("reaper/place", "function rimvisuals:tune/kill_prepare",
                  "function rimvisuals:reaper/impact with storage rimvisuals:kill_fx",
                  "execute if score @s rv.death matches 3 run return run function rimvisuals:warden/start",
                  "execute if score @s rv.death matches 2 run return run execute summon minecraft:item_display run function rimvisuals:phantom/start",
                  "function rimvisuals:reaper/scene")
    pack.function("reaper/impact",
                  "$particle minecraft:dust{color:$(color),scale:$(size)} ~ ~0.35 ~ $(spread) 0.12 $(spread) 0.1 $(count) normal @a[distance=..52]")
    pack.function("reaper/scene",
                  "execute summon minecraft:item_display run function rimvisuals:reaper/body",
                  "execute positioned ^0.43 ^0.80 ^0.30 summon minecraft:item_display run function rimvisuals:reaper/weapon")
    body_nbt = f"{{billboard:\"fixed\",item_display:\"none\",item:{display_item('reaper')},shadow_radius:0.42f,view_range:1.5f,brightness:{{block:10,sky:11}},transformation:{transform(.06,(0,-.10,0))}}}"
    pack.function("reaper/body", "tag @s add rv.reaper", "tp @s ~ ~ ~ ~ 0",
                  "scoreboard players set @s rv.age 0", f"data merge entity @s {body_nbt}")
    weapon_nbt = f"{{billboard:\"fixed\",item_display:\"none\",item:{display_item('scythe')},view_range:1.5f,brightness:{{block:13,sky:13}},transformation:{transform(.03,(0,0,0),15)}}}"
    pack.function("reaper/weapon", "tag @s add rv.scythe", "tp @s ~ ~ ~ ~ 0",
                  "scoreboard players set @s rv.age 0", f"data merge entity @s {weapon_nbt}")
    pack.function("reaper/ring", *paint_ring(1.05, (.90, .20, .20), .73, 31))
    cracks = []
    for spoke in range(9):
        angle = spoke * math.tau / 9 + .11
        for point in range(1, 8):
            radius = .145 * point
            bend = math.sin(spoke * 4.2 + point * 2.4) * .18
            x, z = number(radius * math.cos(angle + bend)), number(radius * math.sin(angle + bend))
            cracks.append(f"particle minecraft:dust{{color:[0.94,0.10,0.14],scale:0.72}} ~{x} ~0.075 ~{z} 0 0 0 0 1 force @a[distance=..40]")
    pack.function("reaper/cracks", *cracks)
    pack.function("reaper/arc", *(
        f"particle minecraft:dust{{color:[0.98,0.28,0.20],scale:0.58}} ^{number(math.sin(i/9*2.15-1)*.93)} ^{number(.96+math.cos(i/9*2.15-1)*.65)} ^0.34 0 0 0 0 1 force @a[distance=..40]"
        for i in range(10)
    ))
    rising = transform(.99,(0,.50,0))
    dissolving = transform(.015,(0,.87,0),-14)
    pack.function("reaper/tick",
                  "scoreboard players add @s rv.age 1",
                  f"execute if score @s rv.age matches 1 run data merge entity @s {{start_interpolation:0,interpolation_duration:8,transformation:{rising}}}",
                  "execute if score @s rv.age matches 1 run function rimvisuals:reaper/ring",
                  "execute if score @s rv.age matches 11 run function rimvisuals:reaper/cracks",
                  "execute if score @s rv.age matches 21 run function rimvisuals:reaper/cracks",
                  "execute if score @s rv.age matches 29 run function rimvisuals:reaper/ring",
                  "execute if score @s rv.age matches 1..10 run particle minecraft:smoke ~ ~0.25 ~ 0.26 0.2 0.26 0.012 4 force @a[distance=..40]",
                  "execute if score @s rv.age matches 22..25 run function rimvisuals:reaper/arc",
                  "execute if score @s rv.age matches 24 run playsound minecraft:entity.player.attack.sweep player @a[distance=..18] ~ ~ ~ 0.55 0.72",
                  f"execute if score @s rv.age matches 41 run data merge entity @s {{start_interpolation:0,interpolation_duration:10,transformation:{dissolving}}}",
                  "execute if score @s rv.age matches 42..49 run particle minecraft:smoke ~ ~0.80 ~ 0.28 0.35 0.28 0.018 4 force @a[distance=..40]",
                  "execute if score @s rv.age matches 52.. run kill @s")
    moves = [(1,8,.99,15), (9,10,.99,-58), (20,6,.99,101), (27,9,.99,18), (41,10,.012,38)]
    pack.function("reaper/weapon_tick",
                  "scoreboard players add @s rv.age 1",
                  *(f"execute if score @s rv.age matches {tick} run data merge entity @s {{start_interpolation:0,interpolation_duration:{duration},transformation:{transform(scale,(0,0,0),angle)}}}"
                    for tick, duration, scale, angle in moves),
                  "execute if score @s rv.age matches 52.. run kill @s")
    phantom_nbt = f'{{billboard:"fixed",item_display:"none",item:{display_item("phantom")},view_range:1.5f,brightness:{{block:11,sky:12}},transformation:{transform(.05,(0,.13,0),-20)}}}'
    pack.function("phantom/start", "tag @s add rv.phantom", "tp @s ~ ~ ~ ~ 0",
                  "scoreboard players set @s rv.age 0", f"data merge entity @s {phantom_nbt}")
    pack.function("phantom/ring", *paint_ring(.86, (.64,.35,.92), .76, 24))
    moves = ((1,9,.81,.67,-12), (11,11,1.00,.95,14), (24,8,.86,1.06,-8), (38,10,.015,1.72,35))
    pack.function("phantom/tick", "scoreboard players add @s rv.age 1",
                  *(f"execute if score @s rv.age matches {tick} run data merge entity @s {{start_interpolation:0,interpolation_duration:{duration},transformation:{transform(scale,(0,y,0),angle)}}}"
                    for tick, duration, scale, y, angle in moves),
                  "execute if score @s rv.age matches 7 run function rimvisuals:phantom/ring",
                  "execute if score @s rv.age matches 19 run function rimvisuals:phantom/ring",
                  "execute if score @s rv.age matches 21 run playsound minecraft:block.amethyst_block.chime player @a[distance=..18] ~ ~ ~ 0.45 0.66",
                  "execute if score @s rv.age matches 16..38 run particle minecraft:reverse_portal ~ ~0.9 ~ 0.31 0.1 0.31 0.045 4 force @a[distance=..40]",
                  "execute if score @s rv.age matches 48.. run kill @s")


def rabbit_functions(pack):
    pack.function("rabbit/toggle",
                  "scoreboard players set @s rv.toggle 0",
                  "execute if entity @s[tag=rv.rabbit_on] run return run function rimvisuals:rabbit/off",
                  "execute if entity @s[gamemode=spectator] run return 0",
                  "tag @s add rv.rabbit_on",
                  'tellraw @s {"text":"RIMVISUALS · Модель включена. Нажми F5 для вида от третьего лица.","color":"gray"}')
    pack.function("rabbit/off", "tag @s remove rv.rabbit_on",
                  'tellraw @s {"text":"RIMVISUALS · Модель выключена.","color":"gray"}')
    pack.function("rabbit/player",
                  "execute unless score @s rv.id matches 1.. run function rimvisuals:player/id",
                  "execute unless score @s rv.model matches 1..4 run scoreboard players set @s rv.model 1",
                  "execute if score #clock rv.var matches 0 run function rimvisuals:rabbit/stride",
                  "scoreboard players operation #owner rv.id = @s rv.id",
                  "scoreboard players operation #pose rv.var = @s rv.model",
                  "scoreboard players operation #pose rv.var *= #two rv.var",
                  "execute if score @s rv.stride matches 1 run scoreboard players add #pose rv.var 1",
                  "scoreboard players set #found rv.var 0",
                  "execute as @e[type=minecraft:item_display,tag=rv.rabbit_shell,distance=..12] if score @s rv.id = #owner rv.id run function rimvisuals:rabbit/follow",
                  "execute unless score #found rv.var matches 1 run execute summon minecraft:item_display run function rimvisuals:rabbit/shell",
                  "effect give @s minecraft:invisibility 1 0 true")
    pack.function("player/id",
                  "scoreboard players add #owners rv.id 1",
                  "scoreboard players operation @s rv.id = #owners rv.id")
    pack.function("rabbit/stride",
                  "execute store result score @s rv.x run data get entity @s Pos[0] 64",
                  "execute store result score @s rv.z run data get entity @s Pos[2] 64",
                  "execute store success score @s rv.moving unless score @s rv.x = @s rv.last_x",
                  "execute unless score @s rv.z = @s rv.last_z run scoreboard players set @s rv.moving 1",
                  "execute if score @s rv.moving matches 1 run scoreboard players add @s rv.stride 1",
                  "execute if score @s rv.moving matches 0 run scoreboard players set @s rv.stride 0",
                  "execute if score @s rv.stride matches 2.. run scoreboard players set @s rv.stride 0",
                  "scoreboard players operation @s rv.last_x = @s rv.x",
                  "scoreboard players operation @s rv.last_z = @s rv.z")
    # Interpolation affects only the display entity; the player's position and hitbox are untouched.
    rabbit_transform = transform(.80,(0,.40,0))
    model_nbt = f"{{billboard:\"fixed\",item_display:\"none\",item:{display_item('rabbit_idle')},view_range:1.0f,teleport_duration:1,shadow_radius:0.37f,transformation:{rabbit_transform}}}"
    pack.function("rabbit/shell", "tag @s add rv.rabbit_shell",
                  "scoreboard players operation @s rv.id = #owner rv.id",
                  "scoreboard players set @s rv.age 0",
                  "tp @s ~ ~ ~ ~ 0", f"data merge entity @s {model_nbt}", "function rimvisuals:rabbit/pose")
    pack.function("rabbit/follow",
                  "execute if score #found rv.var matches 1 run return run kill @s",
                  "scoreboard players set #found rv.var 1", "scoreboard players set @s rv.age 0",
                  "tp @s ~ ~ ~ ~ 0",
                  "execute unless score @s rv.pose = #pose rv.var run function rimvisuals:rabbit/pose")
    pack.function("rabbit/pose",
                  *(f'execute if score #pose rv.var matches {index * 2 + step} run data modify entity @s item.components."minecraft:item_model" set value "rimvisuals:{model}_{pose}"'
                    for index, (model, _) in enumerate(MODELS, 1)
                    for step, pose in enumerate(("idle", "stride"))),
                  "scoreboard players operation @s rv.pose = #pose rv.var")


def cosmetics(pack):
    pack.json("data/rimvisuals/predicate/crouching.json", {"condition": "minecraft:entity_properties", "entity": "this", "predicate": {"flags": {"is_sneaking": True}}})
    pack.json("data/rimvisuals/predicate/low_pose.json", {"condition": "minecraft:any_of", "terms": [
        {"condition": "minecraft:entity_properties", "entity": "this", "predicate": {"flags": {flag: True}}}
        for flag in ("is_swimming", "is_fall_flying")]})
    pack.function("tune/hat_material", "scoreboard players operation #hat_size rv.var = #size rv.var",
                  "scoreboard players operation #hat_height rv.var = #height rv.var")
    pack.function("hat/player",
                  "execute unless score @s rv.id matches 1.. run function rimvisuals:player/id",
                  "scoreboard players operation #owner rv.id = @s rv.id",
                  "function rimvisuals:tune/hat_prepare",
                  "execute if entity @s[tag=rv.rabbit_on] positioned ~ ~1.61 ~ run return run function rimvisuals:hat/fit",
                  "execute if predicate rimvisuals:low_pose positioned ^ ^0.68 ^0.30 run return run function rimvisuals:hat/fit",
                  "execute if predicate rimvisuals:crouching positioned ~ ~1.56 ~ run return run function rimvisuals:hat/fit",
                  "execute positioned ~ ~1.82 ~ run function rimvisuals:hat/fit")
    pack.function("hat/fit",
                  "execute if score #hat_height rv.var matches 1 positioned ~ ~-0.11 ~ run return run function rimvisuals:hat/place",
                  "execute if score #hat_height rv.var matches 3 positioned ~ ~0.15 ~ run return run function rimvisuals:hat/place",
                  "function rimvisuals:hat/place")
    pack.function("hat/place", "scoreboard players set #found rv.var 0",
                  "execute as @e[type=minecraft:item_display,tag=rv.hat,distance=..12] if score @s rv.id = #owner rv.id run function rimvisuals:hat/follow",
                  "execute unless score #found rv.var matches 1 run execute summon minecraft:item_display run function rimvisuals:hat/spawn")
    item = f'{{billboard:"fixed",item_display:"none",item:{display_item("china_hat")},view_range:1.0f,teleport_duration:1,transformation:{transform(.94,(0,0,0))}}}'
    pack.function("hat/spawn", "tag @s add rv.hat", "scoreboard players operation @s rv.id = #owner rv.id",
                  f"data merge entity @s {item}", "function rimvisuals:hat/follow")
    pack.function("hat/follow", "execute if score #found rv.var matches 1 run return run kill @s",
                  "scoreboard players set #found rv.var 1", "scoreboard players set @s rv.age 0", "tp @s ~ ~ ~ ~ 0",
                  "execute unless score @s rv.hat_size = #hat_size rv.var run function rimvisuals:hat/resize")
    pack.function("hat/resize",
                  "scoreboard players operation @s rv.hat_size = #hat_size rv.var",
                  *(f"execute if score @s rv.hat_size matches {size} run data merge entity @s {{start_interpolation:0,interpolation_duration:5,transformation:{transform(scale,(0,0,0))}}}"
                    for size, scale in enumerate((.73,.94,1.19), 1)))


def data_pack():
    pack = Pack("RIMVISUALS-Effects-1.21.11.zip", [94, 1], "RIMVISUALS · эффекты, модели и управление из игры")
    for hook in ("load", "tick"):
        pack.json(f"data/minecraft/tags/function/{hook}.json", {"values": [f"rimvisuals:{hook}"]})
    objectives = [("rv.jump", "minecraft.custom:minecraft.jump"), ("rv.sprint", "minecraft.custom:minecraft.sprint_one_cm"),
                  ("rv.kill_slot", "dummy"), ("rv.hat_size", "dummy"), ("rv.melee_at", "dummy"),
                  ("rv.fx_leave", "minecraft.custom:minecraft.leave_game"),
                  ("rv.fx_join", "dummy"), ("rv.abs_sent", "dummy"), ("rv.amb_sent", "dummy"), ("rv.mods_sent", "dummy"),
                  ("rv.modx_sent", "dummy"),
                  *((f"rv.{name}", "dummy") for name in ("prev", "id", "age", "var", "model", "palette", "pose", "x", "z", "last_x", "last_z", "stride", "moving", "sprint_old", "death", "bridge_seen", "timer", "low_limit", "target_hp", "target_frac", "target_max", "target_near", "target_rem", "tot_size", "focus_age", "focus_id")),
                  *((f"rv.{prefix}{slot}", "dummy") for slot in CONFIG_SLOTS for prefix in ("cfg", "cfgx", "cfgv", "cfgw", "cfgm", "cfg_e", *(key + 'c' for key in PRESETS))),
                  *footprint_objectives(), *marker_objectives(), *utility_objectives(), *friend_objectives(),
                  *extra_combat_objectives(), *player_hud_objectives(), *crystal_anchor_objectives(), *outline_objectives(),
                  *tuning_objectives(), *item_effect_objectives(),
                  ("rv.toggle", "trigger"), ("rv.control", "trigger"), ("rv.bridge", "trigger")]
    pack.function("load", *(f"scoreboard objectives add {name} {kind}" for name,kind in objectives),
                  "scoreboard players add #owners rv.id 0",
                  *(f"scoreboard players add #{name} rv.var 0" for name in ("kills", "jumps", "hits", "blood", "smashes", "melee_time", "ambience_tick")),
                  "scoreboard players set #clock rv.var 0",
                  "scoreboard players set #two rv.var 2",
                  "scoreboard players set #min_int rv.var -2147483648",
                  "scoreboard players set #four rv.var 4",
                  "scoreboard players set #eight rv.var 8",
                  "scoreboard players set #ten rv.var 10",
                  "scoreboard players set #twelve rv.var 12",
                  "scoreboard players set #twenty rv.var 20",
                  "scoreboard players set #sixtyfour rv.var 64",
                  "scoreboard players set #bridge_base rv.var 65536",
                  "scoreboard players set #yaw_turn rv.var 2880",
                  "scoreboard players set #yaw_octant rv.var 360",
                  "tag @a[tag=rv.fx_link] remove rv.fx_link",
                  "function rimvisuals:hitbox/outline_reset",
                  "function rimvisuals:inventory_wire/reset",
                  "function rimvisuals:target_wire/reset",
                  "execute as @a if score @s rv.jump matches 0.. run scoreboard players operation @s rv.prev = @s rv.jump")
    pack.function("tick",
                  "scoreboard players add #melee_time rv.var 1",
                  "scoreboard players add #ambience_tick rv.var 1",
                  "scoreboard players enable @a rv.toggle",
                  "scoreboard players enable @a rv.control",
                  "scoreboard players enable @a rv.bridge",
                  "execute as @a[scores={rv.toggle=1..}] at @s run function rimvisuals:rabbit/toggle",
                  "execute as @a[scores={rv.control=1..}] at @s run function rimvisuals:controls/apply",
                  "function rimvisuals:tune/tick",
                  "execute as @a[scores={rv.bridge=65536..}] run function rimvisuals:bridge/receive",
                  "execute as @a unless score @s rv.prev matches 0.. run scoreboard players set @s rv.prev 0",
                  "execute as @a[gamemode=!spectator,tag=!rv.no_jump] at @s if score @s rv.jump > @s rv.prev run function rimvisuals:jump/start",
                  "execute as @a if score @s rv.jump matches 0.. run scoreboard players operation @s rv.prev = @s rv.jump",
                  "scoreboard players add #clock rv.var 1",
                  "execute if score #clock rv.var matches 6.. run scoreboard players set #clock rv.var 0",
                  "execute as @a[tag=!rv.steps_on,scores={rv.print_old=0..}] run scoreboard players reset @s rv.print_old",
                  *(f"execute if score #clock rv.var matches {tick} as @a[tag=rv.steps_on,gamemode=!spectator] at @s run function rimvisuals:footprint/player" for tick in (0, 2, 4)),
                  *(f"execute if score #clock rv.var matches {tick} as @a[{selector},gamemode=!spectator] at @s run function rimvisuals:winter/view"
                    for tick in (0, 3) for selector in ("tag=rv.snow_on,tag=!rv.aurora_on", "tag=rv.aurora_on")),
                  "function rimvisuals:events/tick",
                  "function rimvisuals:inventory_wire/tick",
                  "function rimvisuals:target_wire/tick",
                  "function rimvisuals:hitbox/outline_tick",
                  "function rimvisuals:combat_more/tick",
                  "function rimvisuals:utilities/tick",
                  "function rimvisuals:friends/tick",
                  "function rimvisuals:reaper/cache_tick",
                  "execute if score #clock rv.var matches 0 if entity @a[tag=rv.fx_link,tag=rv.outline_on] run function rimvisuals:hitbox/outline_sample",
                  "execute as @a[gamemode=!spectator,tag=!rv.no_kill] at @s run function rimvisuals:reaper/watch",
                  "execute as @a[gamemode=!spectator,tag=rv.no_kill,tag=rv.health_on] at @s run function rimvisuals:reaper/watch",
                  "execute as @a[gamemode=!spectator,tag=rv.no_kill,tag=!rv.health_on,tag=rv.target_on] at @s run function rimvisuals:reaper/watch",
                  "execute if score #clock rv.var matches 0 as @a[gamemode=!spectator,tag=rv.no_kill,tag=!rv.health_on,tag=!rv.target_on,tag=rv.hitbox_on] at @s run function rimvisuals:reaper/watch",
                  "execute if score #clock rv.var matches 0 as @a[gamemode=!spectator,tag=rv.no_kill,tag=!rv.health_on,tag=!rv.target_on,tag=!rv.hitbox_on,tag=rv.fx_link,tag=rv.outline_on] at @s run function rimvisuals:reaper/watch",
                  *(f"execute if score #clock rv.var matches {tick} as @a[gamemode=!spectator,tag=rv.last_focus_on,scores={{rv.focus_age=1..}}] at @s run function rimvisuals:world/last_focus_view" for tick in (0, 3)),
                  "scoreboard players remove @a[scores={rv.focus_age=1..}] rv.focus_age 1",
                  "execute as @a[tag=!rv.health_on,tag=rv.health_visible] run function rimvisuals:world/health_clear",
                  "execute if score #clock rv.var matches 0 as @a[gamemode=!spectator,tag=!rv.target_hud_sent] at @s run function rimvisuals:hud/tick",
                  "tag @a[tag=rv.target_hud_sent] remove rv.target_hud_sent",
                  "execute if score #clock rv.var matches 0 as @a[gamemode=spectator,tag=rv.hud_active] run function rimvisuals:hud/clear",
                  *(f"execute if score #clock rv.var matches {tick} as @a[gamemode=!spectator,tag=rv.block_on] at @s run function rimvisuals:world/block" for tick in (0, 3)),
                  "execute if score #clock rv.var matches 0 as @a[gamemode=!spectator,tag=rv.item_on] at @s run function rimvisuals:world/items",
                  "execute as @a[tag=rv.rabbit_on,gamemode=!spectator] at @s rotated ~ 0 run function rimvisuals:rabbit/player",
                  "execute as @a[tag=rv.hat_on,gamemode=!spectator] at @s rotated ~ 0 run function rimvisuals:hat/player",
                  "execute as @a[gamemode=!spectator,scores={rv.sprint=1..}] at @s run function rimvisuals:trail/player",
                  *(f"execute in minecraft:{dimension} run function rimvisuals:dimension" for dimension in ("overworld","the_nether","the_end")))
    pack.function("dimension",
                  "function rimvisuals:combat_more/dimension",
                  "function rimvisuals:crystal_anchor/dimension",
                  "execute as @e[type=minecraft:marker,tag=rv.jump,distance=0..] at @s run function rimvisuals:jump/tick",
                  *(f"execute as @e[type=minecraft:marker,tag=rv.{name},distance=0..] at @s run function rimvisuals:combat/{name}_tick" for name in ("flash", "blood", "mace")),
                  "execute as @e[type=minecraft:item_display,tag=rv.reaper,distance=0..] at @s run function rimvisuals:reaper/tick",
                  "execute as @e[type=minecraft:item_display,tag=rv.scythe,distance=0..] at @s run function rimvisuals:reaper/weapon_tick",
                  "execute as @e[type=minecraft:item_display,tag=rv.phantom,distance=0..] at @s run function rimvisuals:phantom/tick",
                  "execute as @e[type=minecraft:item_display,tag=rv.warden_body,distance=0..] at @s run function rimvisuals:warden/body_tick",
                  "execute as @e[type=minecraft:item_display,tag=rv.warden_halo,distance=0..] at @s run function rimvisuals:warden/halo_tick",
                  "execute as @e[type=minecraft:item_display,tag=rv.totem,distance=0..] at @s run function rimvisuals:items/totem_tick",
                  "execute as @e[type=minecraft:item_display,tag=rv.footprint,distance=0..] run function rimvisuals:footprint/tick",
                  "execute as @e[type=minecraft:marker,tag=rv.apple,distance=0..] at @s run function rimvisuals:items/apple_tick",
                  "function rimvisuals:items/tnt_dimension",
                  "scoreboard players add @e[type=minecraft:marker,tag=rv.aim,distance=0..] rv.age 1",
                  "kill @e[type=minecraft:marker,tag=rv.aim,distance=0..,scores={rv.age=3..}]",
                  *(f"execute if score #clock rv.var matches {tick} as @a[distance=0..,tag=!rv.no_trails,tag=!rv.no_pearl,gamemode=!spectator] at @s run function rimvisuals:trail/pearl_view" for tick in (0, 3)),
                  *(f"execute if score #clock rv.var matches {tick} as @a[distance=0..,tag=!rv.no_trails,tag=!rv.no_projectile,gamemode=!spectator] at @s run function rimvisuals:trail/proj_view" for tick in (0, 3)),
                  "execute as @a[distance=0..,tag=rv.damage_on,gamemode=!spectator] at @s at @e[distance=..20,nbt={HurtTime:10s},sort=nearest,limit=12] run function rimvisuals:combat/damage_particles",
                  "scoreboard players add @e[type=minecraft:item_display,tag=rv.rabbit_shell,distance=0..] rv.age 1",
                  "kill @e[type=minecraft:item_display,tag=rv.rabbit_shell,distance=0..,scores={rv.age=4..}]",
                  "scoreboard players add @e[type=minecraft:item_display,tag=rv.hat,distance=0..] rv.age 1",
                  "kill @e[type=minecraft:item_display,tag=rv.hat,distance=0..,scores={rv.age=4..}]")
    jump_functions(pack)
    reaper_functions(pack)
    build_warden_scene(pack, display_item, transform, paint_ring)
    build_kill_cache(pack)
    rabbit_functions(pack)
    cosmetics(pack)
    build_combat(pack, paint_ring)
    build_extra_combat(pack)
    build_crystal_anchor(pack)
    build_controls(pack)
    build_visual_events(pack)
    build_item_effects(pack, transform, paint_ring)
    build_world_visuals(pack, number)
    build_hud(pack)
    build_hitbox(pack)
    build_player_hud(pack)
    build_inventory_wire(pack)
    build_target_wire(pack)
    build_markers(pack)
    build_utilities(pack)
    build_friends(pack)
    build_footprints(pack, display_item, transform)
    build_winter(pack, number)
    build_tuning(pack)
    build_tune_wire(pack)
    status = [{"text": "RIMVISUALS", "color": "gray"}]
    for name, label in (("jumps", "Прыжки"), ("kills", "Жнец"), ("hits", "Попадания"), ("blood", "BloodHit"), ("smashes", "Булава")):
        status.extend(({"text": f" · {label} "}, {"score": {"name": f"#{name}", "objective": "rv.var"}}))
    pack.function("status", "tellraw @s " + json.dumps(status, ensure_ascii=False))
    return pack


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--preset-templates", type=Path)
    parser.add_argument("--tuning-schema", type=Path)
    parser.add_argument("--vanilla-client", type=Path, help="Installed vanilla 1.21.11 client JAR for the Hand Finish pack")
    args = parser.parse_args()
    destination = args.output
    destination.mkdir(parents=True, exist_ok=True)
    print(data_pack().write(destination))
    print(models().write(destination))
    print(crosshair_assets().write(destination))
    presets = [preset.write(destination) for preset in lighting_packs(Pack)]
    presets.extend(build_material_packs(destination).values())
    presets.extend(build_view_preset_packs(destination).values())
    presets.append(hand_lighting_pack(Pack).write(destination))
    if args.vanilla_client:
        presets.append(hand_finish_pack(Pack, args.vanilla_client).write(destination))
    for path in presets:
        print(path)
    underwater = water_fog_pack(Pack).write(destination)
    print(underwater)
    if args.preset_templates is not None:
        with zipfile.ZipFile(args.preset_templates, "w") as archive:
            for path in sorted(presets):
                archive.write(path, path.name)
            archive.write(underwater, underwater.name)
    if args.tuning_schema is not None:
        write_tuning_schema(args.tuning_schema)
