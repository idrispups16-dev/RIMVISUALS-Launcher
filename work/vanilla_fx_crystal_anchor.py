"""World-space crystal and respawn anchor effects for the vanilla data pack."""

import math

from vanilla_fx_anchor_settings import ANCHOR_INTERVALS, build_anchor_settings


ANCHOR_VIEWERS = "@a[tag=rv.anchor_fade_on,gamemode=!spectator,distance=..32]"
ANCHOR_PROBE = "@e[type=minecraft:marker,tag=rv.anchor_probe,distance=..0.05,limit=1]"
CRYSTAL_SHAPE_END = 16
CRYSTAL_SHAPE_LIMIT = 12

# Trigger tick, interpolation ticks, orbital radius, height, yaw, width, height of shard.
CRYSTAL_SHAPES = {
    "scale": (
        ("purple_stained_glass", "crying_obsidian"),
        ((0, 0, .51, .65, 8, .10, .24), (1, 2, .78, .81, 43, .29, .59),
         (3, 3, 1.06, .99, 92, .47, .84), (6, 3, 1.19, 1.09, 145, .41, .71),
         (9, 3, 1.31, 1.24, 194, .20, .39), (12, 3, 1.46, 1.43, 247, .025, .06)),
    ),
    "fade": (
        ("magenta_stained_glass", "light_blue_stained_glass"),
        ((0, 0, .76, .71, 42, .08, .24), (1, 2, .91, .91, 73, .17, .50),
         (3, 3, 1.04, 1.12, 111, .28, .70), (6, 3, 1.14, 1.37, 163, .21, .57),
         (9, 3, 1.25, 1.60, 215, .10, .29), (12, 3, 1.34, 1.82, 274, .012, .035)),
    ),
}


def crystal_anchor_objectives():
    return tuple((f"rv.{name}", "dummy") for name in (
        "crys_scale", "crys_fade", "crys_link", "anchor_stamp", "anchor_charge",
        "anc_color", "anc_scale", "anc_time", "anc_pulse",
    ))


def build_crystal_anchor(pack):
    pack.function("crystal_anchor/dimension",
                  "function rimvisuals:crystal_anchor/crystals",
                  "function rimvisuals:crystal_anchor/anchors")
    build_crystal_lifecycles(pack)
    build_anchor_lifecycle(pack)


def argb(alpha, rgb):
    color = (alpha << 24) | rgb
    return color - (1 << 32) if color >= (1 << 31) else color


def build_crystal_lifecycles(pack):
    tick = []
    for mode, frames in (
        ("scale", ((0, .42, .72), (2, .75, .81), (4, 1.13, .91), (6, 1.46, 1.01), (9, 1.30, .86))),
        ("fade", ((0, 1.15, 38), (2, 1.15, 77), (4, 1.18, 125), (6, 1.21, 176), (9, 1.24, 224))),
    ):
        objective = f"rv.crys_{mode}"
        viewers = f"@a[tag=rv.crystal_{mode}_on,gamemode=!spectator,distance=..28]"
        active = f"@e[type=minecraft:end_crystal,tag=rv.crys_{mode}_active,distance=0..,limit=12]"
        shapes = f"@e[type=minecraft:block_display,tag=rv.crys_{mode}_shape,distance=0..]"
        build_crystal_geometry(pack, mode, objective, viewers, shapes)
        tick.extend((
            f"execute as {shapes} at @s run function rimvisuals:crystal_anchor/{mode}_shape_tick",
            f"execute as {active} at @s run function rimvisuals:crystal_anchor/{mode}_tick",
            f"execute if entity @a[tag=rv.crystal_{mode}_on,gamemode=!spectator,distance=0..] run function rimvisuals:crystal_anchor/{mode}_observe",
        ))
        pack.function(f"crystal_anchor/{mode}_observe",
                      f"execute store result score #crystal_active rv.var if entity {active}",
                      f"execute as @a[tag=rv.crystal_{mode}_on,gamemode=!spectator,distance=0..,sort=random,limit=8] at @s if score #crystal_active rv.var matches ..5 run function rimvisuals:crystal_anchor/{mode}_nearby")
        pack.function(f"crystal_anchor/{mode}_nearby",
                      f"execute as @e[type=minecraft:end_crystal,tag=!rv.crys_{mode}_seen,distance=..28,sort=nearest,limit=6] at @s if score #crystal_active rv.var matches ..5 run function rimvisuals:crystal_anchor/{mode}_start")
        pack.function(f"crystal_anchor/{mode}_start",
                      f"tag @s add rv.crys_{mode}_seen",
                      f"tag @s add rv.crys_{mode}_active",
                      "scoreboard players add #crystal_active rv.var 1",
                      f"scoreboard players operation @s {objective} = #melee_time rv.var",
                      f"function rimvisuals:crystal_anchor/{mode}_0",
                      f"function rimvisuals:crystal_anchor/{mode}_geometry")
        pack.function(f"crystal_anchor/{mode}_tick",
                      "scoreboard players operation #crystal_age rv.var = #melee_time rv.var",
                      f"scoreboard players operation #crystal_age rv.var -= @s {objective}",
                      *(f"execute if score #crystal_age rv.var matches {age} if entity {viewers} run function rimvisuals:crystal_anchor/{mode}_{age}"
                        for age, *_ in frames[1:]),
                      f"execute if score #crystal_age rv.var matches 11.. run tag @s remove rv.crys_{mode}_active")

        for age, radius, strength in frames:
            if mode == "scale":
                dust = f"minecraft:dust{{color:[.84,.28,1.0],scale:{strength}}}"
                pack.function(f"crystal_anchor/{mode}_{age}", *(
                    f"particle {dust} ~{radius * math.cos(theta):.3f} ~{1.06 + .46 * math.sin(2 * theta):.3f} ~{radius * math.sin(theta):.3f} 0 0 0 0 1 normal {viewers}"
                    for theta in (math.tau * point / 12 for point in range(12))
                ))
            else:
                aura = f"minecraft:entity_effect{{color:{argb(strength, 0xF8A6FF)}}}"
                pack.function(f"crystal_anchor/{mode}_{age}", *(
                    f"particle {aura} ~{radius * math.cos(theta):.3f} ~{.84 + .63 * (point % 2):.3f} ~{radius * math.sin(theta):.3f} .035 .04 .035 .005 2 normal {viewers}"
                    for point, theta in enumerate(math.tau * point / 8 + age * .11 for point in range(8))
                ))
    pack.function("crystal_anchor/crystals", *tick)


def snbt_vector(values):
    return "[" + ",".join(f"{value:.6f}f" for value in values) + "]"


def shard_pose(radius, height, spin, width, length, shard):
    yaw = math.radians(spin + 180 * shard)
    roll = math.radians(26 if shard == 0 else -31)
    if shard:
        height += .18
        width *= .69
        length *= .76
    scale = width, length, width
    half_yaw, half_roll = yaw / 2, roll / 2
    sy, cy = math.sin(half_yaw), math.cos(half_yaw)
    sr, cr = math.sin(half_roll), math.cos(half_roll)
    rotation = sy * sr, sy * cr, cy * sr, cy * cr

    # A block display starts at its corner. Translate the rotated/scaled center onto the orbit.
    rolled_x = (width * math.cos(roll) - length * math.sin(roll)) / 2
    rolled_y = (width * math.sin(roll) + length * math.cos(roll)) / 2
    cos_yaw, sin_yaw = math.cos(yaw), math.sin(yaw)
    offset = (
        radius * cos_yaw - (rolled_x * cos_yaw + width / 2 * sin_yaw),
        height - rolled_y,
        radius * sin_yaw - (-rolled_x * sin_yaw + width / 2 * cos_yaw),
    )
    return (f"{{translation:{snbt_vector(offset)},left_rotation:{snbt_vector(rotation)},"
            f"scale:{snbt_vector(scale)},right_rotation:[0f,0f,0f,1f]}}")


def build_crystal_geometry(pack, mode, objective, viewers, shapes):
    materials, frames = CRYSTAL_SHAPES[mode]
    path = f"crystal_anchor/{mode}_shape"
    function = f"rimvisuals:{path}"
    mode_tag = f"rv.crys_{mode}_shape"
    pack.function(f"crystal_anchor/{mode}_geometry",
                  "scoreboard players set #crys_shapes rv.var 0",
                  f"execute store result score #crys_shapes rv.var if entity {shapes}",
                  f"execute if score #crys_shapes rv.var matches {CRYSTAL_SHAPE_LIMIT - 1}.. run return 0",
                  f"execute unless score @s rv.crys_link matches 1.. run function {function}_link",
                  "scoreboard players operation #crys_owner rv.crys_link = @s rv.crys_link",
                  *(f"execute summon minecraft:block_display run function {function}_init_{shard}"
                    for shard in range(len(materials))))
    pack.function(f"{path}_link",
                  "scoreboard players add #crys_serial rv.crys_link 1",
                  "scoreboard players operation @s rv.crys_link = #crys_serial rv.crys_link")
    for shard, material in enumerate(materials):
        pack.function(f"{path}_init_{shard}",
                      f"tag @s add {mode_tag}",
                      f"tag @s add {mode_tag}_{shard}",
                      f"scoreboard players operation @s {objective} = #melee_time rv.var",
                      "scoreboard players operation @s rv.crys_link = #crys_owner rv.crys_link",
                      f'data merge entity @s {{block_state:{{Name:"minecraft:{material}"}},'
                      'billboard:"fixed",width:3.5f,height:3f,view_range:0.44f,shadow_radius:0f,'
                      'brightness:{block:13,sky:11}}',
                      f"function {function}_frame_0")

    pack.function(f"{path}_tick",
                  f"execute unless entity {viewers} run return run kill @s",
                  f"function {function}_follow")
    pack.function(f"{path}_follow",
                  "execute unless score @s rv.crys_link matches 1.. run return run kill @s",
                  "scoreboard players operation #crys_owner rv.crys_link = @s rv.crys_link",
                  "scoreboard players set #crys_alive rv.var 0",
                  "execute as @e[type=minecraft:end_crystal,distance=..0.20] "
                  "if score @s rv.crys_link = #crys_owner rv.crys_link run scoreboard players set #crys_alive rv.var 1",
                  "execute if score #crys_alive rv.var matches 0 run return run kill @s",
                  "scoreboard players operation #crys_shape_age rv.var = #melee_time rv.var",
                  f"scoreboard players operation #crys_shape_age rv.var -= @s {objective}",
                  *(f"execute if score #crys_shape_age rv.var matches {age} run function {function}_frame_{age}"
                    for age, *_ in frames[1:]),
                  f"execute if score #crys_shape_age rv.var matches {CRYSTAL_SHAPE_END}.. run kill @s")

    for age, duration, radius, height, spin, width, length in frames:
        pack.function(f"{path}_frame_{age}", *(
            f"execute if entity @s[tag={mode_tag}_{shard}] run data merge entity @s "
            f"{{start_interpolation:0,interpolation_duration:{duration},"
            f"transformation:{shard_pose(radius, height, spin, width, length, shard)}}}"
            for shard in range(len(materials))
        ))


def build_anchor_lifecycle(pack):
    build_anchor_settings(pack, ANCHOR_VIEWERS, argb)
    charged_block = {"blocks": "minecraft:respawn_anchor", "state": {"charges": {"min": "1", "max": "4"}}}
    anchor_location = {"condition": "minecraft:location_check", "predicate": {
        "block": charged_block,
    }}
    for name, trigger, location in (
        ("anchor_charge", "item_used_on_block", [anchor_location,
         {"condition": "minecraft:match_tool", "predicate": {"items": "minecraft:glowstone", "count": {"min": 1}}}]),
        ("anchor_use", "default_block_use", [{"condition": "minecraft:any_of", "terms": [anchor_location,
         {"condition": "minecraft:location_check", "predicate": {"block": {"blocks": "minecraft:air"}}},
        ]}]),
    ):
        pack.json(f"data/rimvisuals/advancement/crystal_anchor/{name}.json", {
            "criteria": {"use": {"trigger": f"minecraft:{trigger}", "conditions": {
                "player": {"nbt": '{Tags:["rv.anchor_fade_on"]}'}, "location": location,
            }}},
            "rewards": {"function": f"rimvisuals:crystal_anchor/{name}"},
        })

    pack.function("crystal_anchor/anchors",
                  "execute as @e[type=minecraft:block_display,tag=rv.anchor_ghost,distance=0..] at @s run function rimvisuals:crystal_anchor/ghost_tick",
                  "execute as @e[type=minecraft:marker,tag=rv.anchor_probe,distance=0..] at @s run function rimvisuals:crystal_anchor/probe_tick",
                  "execute as @a[tag=rv.anchor_fade_on,gamemode=!spectator,distance=0..,sort=random,limit=8] at @s run function rimvisuals:crystal_anchor/anchor_watch")
    for name, reason in (("anchor_watch", 0), ("anchor_charge", 1), ("anchor_use", 2)):
        reward = () if reason == 0 else (
            f"advancement revoke @s only rimvisuals:crystal_anchor/{name}",
            "execute unless entity @s[tag=rv.anchor_fade_on,gamemode=!spectator] run return 0",
            "function rimvisuals:tune/anchor_prepare",
        )
        pack.function(f"crystal_anchor/{name}", *reward,
                      f"scoreboard players set #anchor_reason rv.var {reason}",
                      "scoreboard players set #anchor_ray rv.var 0",
                      "execute at @s anchored eyes positioned ^ ^ ^0.1 run function rimvisuals:crystal_anchor/anchor_ray")
    pack.function("crystal_anchor/anchor_ray",
                  "scoreboard players add #anchor_ray rv.var 1",
                  "execute if block ~ ~ ~ minecraft:respawn_anchor align xyz positioned ~.5 ~.5 ~.5 run return run function rimvisuals:crystal_anchor/anchor_found",
                  f"execute if score #anchor_reason rv.var matches 2 align xyz positioned ~.5 ~.5 ~.5 if block ~ ~ ~ minecraft:air as {ANCHOR_PROBE} run return run function rimvisuals:crystal_anchor/anchor_removed",
                  "execute if score #anchor_ray rv.var matches 24.. run return 0",
                  "execute unless block ~ ~ ~ #rimvisuals:ray_pass run return 0",
                  "execute positioned ^ ^ ^0.25 run return run function rimvisuals:crystal_anchor/anchor_ray")
    pack.function("crystal_anchor/anchor_found",
                  "scoreboard players set #anchor_level rv.var 0",
                  *(f"execute if block ~ ~ ~ minecraft:respawn_anchor[charges={level}] run scoreboard players set #anchor_level rv.var {level}"
                    for level in range(1, 5)),
                  "execute unless score #anchor_level rv.var matches 1..4 run return 0",
                  f"execute if entity {ANCHOR_PROBE} as {ANCHOR_PROBE} run return run function rimvisuals:crystal_anchor/probe_refresh",
                  "execute store result score #anchor_probes rv.var if entity @e[type=minecraft:marker,tag=rv.anchor_probe,distance=0..]",
                  "execute if score #anchor_probes rv.var matches 24.. run return 0",
                  "execute summon minecraft:marker run function rimvisuals:crystal_anchor/probe_init")
    pack.function("crystal_anchor/probe_init", "tag @s add rv.anchor_probe",
                  "function rimvisuals:crystal_anchor/probe_refresh")
    pack.function("crystal_anchor/probe_refresh",
                  "execute if score #anchor_reason rv.var matches 1 if score @s rv.anchor_charge = #anchor_level rv.var if score @s rv.anc_pulse = #melee_time rv.var run return 0",
                  "scoreboard players operation @s rv.anchor_stamp = #melee_time rv.var",
                  "scoreboard players operation @s rv.anchor_charge = #anchor_level rv.var",
                  "execute if score #anchor_reason rv.var matches 1..2 run function rimvisuals:crystal_anchor/anchor_pulse_start")
    pack.function("crystal_anchor/anchor_pulse_start",
                  "function rimvisuals:crystal_anchor/capture_style",
                  "scoreboard players operation @s rv.anc_pulse = #melee_time rv.var",
                  "function rimvisuals:crystal_anchor/anchor_pulse_0")
    pack.function("crystal_anchor/probe_tick",
                  "scoreboard players operation #anchor_idle rv.var = #melee_time rv.var",
                  "scoreboard players operation #anchor_idle rv.var -= @s rv.anchor_stamp",
                  "execute if score @s rv.anc_pulse = @s rv.anc_pulse run function rimvisuals:crystal_anchor/anchor_pulse_tick",
                  "execute if score #anchor_idle rv.var matches 3.. unless score @s rv.anc_pulse = @s rv.anc_pulse run kill @s")
    pack.function("crystal_anchor/anchor_removed",
                  "execute if dimension minecraft:the_nether run return 0",
                  "scoreboard players operation #anchor_idle rv.var = #melee_time rv.var",
                  "scoreboard players operation #anchor_idle rv.var -= @s rv.anchor_stamp",
                  "execute unless score #anchor_idle rv.var matches 0..2 run return 0",
                  "execute store result score #anchor_ghosts rv.var if entity @e[type=minecraft:block_display,tag=rv.anchor_ghost,distance=0..]",
                  "execute if score #anchor_ghosts rv.var matches ..7 run function rimvisuals:crystal_anchor/ghost_place",
                  "kill @s")
    pack.function("crystal_anchor/ghost_place",
                  "scoreboard players operation #anchor_level rv.var = @s rv.anchor_charge",
                  "execute summon minecraft:block_display run function rimvisuals:crystal_anchor/ghost_init")
    pack.function("crystal_anchor/ghost_init",
                  "tag @s add rv.anchor_ghost",
                  "scoreboard players operation @s rv.anchor_stamp = #melee_time rv.var",
                  "function rimvisuals:crystal_anchor/capture_style",
                  "function rimvisuals:crystal_anchor/capture_scale",
                  "data merge entity @s {view_range:0.50f,width:1.5f,height:1.5f,shadow_radius:0f,brightness:{block:13,sky:9}}",
                  *(f'execute if score #anchor_level rv.var matches {level} run data merge entity @s {{block_state:{{Name:"minecraft:respawn_anchor",Properties:{{charges:"{level}"}}}}}}'
                    for level in range(1, 5)),
                  "function rimvisuals:crystal_anchor/ghost_scale_0",
                  "function rimvisuals:crystal_anchor/ghost_pulse_0")
    pulse_steps = []
    ghost_steps = []
    for speed, interval in enumerate(ANCHOR_INTERVALS, 1):
        timing = f"if score @s rv.anc_time matches {speed}"
        pulse_steps.extend(
            f"execute {timing} if score #anchor_pulse_age rv.var matches {frame * interval} "
            f"if block ~ ~ ~ minecraft:respawn_anchor if entity {ANCHOR_VIEWERS} run function rimvisuals:crystal_anchor/anchor_pulse_{frame}"
            for frame in (1, 2)
        )
        pulse_steps.append(
            f"execute {timing} if score #anchor_pulse_age rv.var matches {2 * interval + 2}.. run scoreboard players reset @s rv.anc_pulse"
        )
        for frame in (1, 2, 3):
            scale_age = 1 + (frame - 1) * interval
            ghost_steps.extend((
                f"execute {timing} if score @s rv.age matches {scale_age} run function rimvisuals:crystal_anchor/ghost_scale_{frame}",
                f"execute {timing} if score @s rv.age matches {scale_age + interval // 2} run function rimvisuals:crystal_anchor/ghost_pulse_{frame}",
            ))
        ghost_steps.append(f"execute {timing} if score @s rv.age matches {2 + 3 * interval}.. run kill @s")
    pack.function("crystal_anchor/anchor_pulse_tick",
                  "execute unless score @s rv.anc_time matches 1..3 run return run scoreboard players reset @s rv.anc_pulse",
                  "scoreboard players operation #anchor_pulse_age rv.var = #melee_time rv.var",
                  "scoreboard players operation #anchor_pulse_age rv.var -= @s rv.anc_pulse",
                  *pulse_steps)
    pack.function("crystal_anchor/ghost_tick",
                  f"execute unless entity {ANCHOR_VIEWERS} run return run kill @s",
                  "execute unless block ~ ~ ~ minecraft:air run return run kill @s",
                  "execute unless score @s rv.anc_time matches 1..3 run return run kill @s",
                  "scoreboard players operation @s rv.age = #melee_time rv.var",
                  "scoreboard players operation @s rv.age -= @s rv.anchor_stamp",
                  *ghost_steps)
