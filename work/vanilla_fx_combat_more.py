"""Vanilla hit confirmation, health loss, sword arcs, and TNT shockwaves."""

import math

from vanilla_fx_events import event_line
from vanilla_fx_sword_settings import SWORD_STORAGE, build_sword_settings


BLAST_VIEWERS = "@a[tag=rv.explosion_effects_on,gamemode=!spectator,distance=..48]"
SWORD_ARCS = "@e[type=minecraft:marker,tag=rv.sword_arc,distance=0..,limit=12]"


def extra_combat_objectives():
    return tuple((f"rv.{name}", "dummy") for name in (
        "hit_at", "sword_at", "sword_step", "damage_at", "damage_hp", "hurt_at",
    ))


def build_extra_combat(pack):
    build_hit_events(pack)
    build_sword_trails(pack)
    build_damage_events(pack)
    build_explosion_effects(pack)
    pack.function("combat_more/dimension",
                  f"execute as {SWORD_ARCS} at @s run function rimvisuals:combat_more/sword_tick",
                  "function rimvisuals:combat_more/explosion_tick")


def build_hit_events(pack):
    confirmed_damage = {"blocked": False, "taken": {"min": 0.001}}
    for key, player, damage in (
        ("hit_marker", {"nbt": '{Tags:["rv.fx_link","rv.hit_marker_on"]}'}, confirmed_damage),
        ("sword_trail", {"nbt": '{Tags:["rv.sword_trails_on"]}',
                         "equipment": {"mainhand": {"items": "#minecraft:swords"}}},
         {**confirmed_damage, "type": {"is_direct": True, "tags": [
             {"id": "rimvisuals:melee", "expected": True},
             {"id": "minecraft:mace_smash", "expected": False},
         ]}}),
    ):
        pack.json(f"data/rimvisuals/advancement/combat_more/{key}.json", {
            "criteria": {"impact": {"trigger": "minecraft:player_hurt_entity", "conditions": {
                "player": player, "damage": damage, "entity": {"effects": {}},
            }}},
            "rewards": {"function": f"rimvisuals:combat_more/{key}"},
        })

    pack.function("combat_more/hit_marker",
                  "advancement revoke @s only rimvisuals:combat_more/hit_marker",
                  "execute unless entity @s[tag=rv.fx_link,tag=rv.hit_marker_on] run return 0",
                  "execute unless score @s rv.fx_leave = @s rv.fx_join run return 0",
                  "execute if score @s rv.hit_at = #melee_time rv.var run return 0",
                  "scoreboard players operation @s rv.hit_at = #melee_time rv.var",
                  'tellraw @s {text:"RIMVISUALS FX 1 HIT 1",color:"dark_gray"}')

def build_sword_trails(pack):
    build_sword_settings(pack)
    pack.function("combat_more/sword_trail",
                  "advancement revoke @s only rimvisuals:combat_more/sword_trail",
                  "execute unless entity @s[tag=rv.sword_trails_on,gamemode=!spectator] run return 0",
                  "execute unless items entity @s weapon.mainhand #minecraft:swords run return 0",
                  "execute if score @s rv.sword_at = #melee_time rv.var run return 0",
                  "scoreboard players operation @s rv.sword_at = #melee_time rv.var",
                  "execute at @s rotated ~ 0 run function rimvisuals:combat_more/sword_spawn")
    pack.function("combat_more/sword_spawn",
                  f"execute store result score #sword_arcs rv.var if entity {SWORD_ARCS}",
                  "execute if score #sword_arcs rv.var matches 12.. run return 0",
                  "execute unless score @s rv.id matches 1.. run function rimvisuals:player/id",
                  "scoreboard players operation #sword_owner rv.id = @s rv.id",
                  "function rimvisuals:tune/sword_prepare",
                  "execute summon minecraft:marker run function rimvisuals:combat_more/sword_start",
                  f"function rimvisuals:combat_more/sword_arc_0 with storage {SWORD_STORAGE} arc")
    pack.function("combat_more/sword_start",
                  "tag @s add rv.sword_arc",
                  "tp @s ~ ~ ~ ~ 0",
                  "scoreboard players operation @s rv.id = #sword_owner rv.id",
                  "scoreboard players operation @s rv.timer = #melee_time rv.var",
                  "scoreboard players operation @s rv.sword_step = #sword_step rv.var",
                  f"data modify entity @s data set from storage {SWORD_STORAGE} arc")
    pack.function("combat_more/sword_tick",
                  "scoreboard players operation #sword_age rv.var = #melee_time rv.var",
                  "scoreboard players operation #sword_age rv.var -= @s rv.timer",
                  "execute unless score @s rv.sword_step matches 1..3 run return run kill @s",
                  "scoreboard players operation #sword_last rv.var = @s rv.sword_step",
                  "scoreboard players operation #sword_last rv.var += @s rv.sword_step",
                  "scoreboard players operation #sword_last rv.var += @s rv.sword_step",
                  "execute if score #sword_age rv.var > #sword_last rv.var run return run kill @s",
                  "execute unless score #sword_age rv.var matches 1..9 run return 0",
                  "scoreboard players operation #sword_phase rv.var = #sword_age rv.var",
                  "scoreboard players operation #sword_phase rv.var %= @s rv.sword_step",
                  "execute unless score #sword_phase rv.var matches 0 run return 0",
                  "scoreboard players operation #sword_frame rv.var = #sword_age rv.var",
                  "scoreboard players operation #sword_frame rv.var /= @s rv.sword_step",
                  "scoreboard players operation #sword_owner rv.id = @s rv.id",
                  f"data modify storage {SWORD_STORAGE} arc set from entity @s data",
                  "execute as @a[tag=rv.sword_trails_on,gamemode=!spectator,distance=..16] if score @s rv.id = #sword_owner rv.id run function rimvisuals:combat_more/sword_frame")
    pack.function("combat_more/sword_frame",
                  *(f"execute if score #sword_frame rv.var matches {frame} run function "
                    f"rimvisuals:combat_more/sword_arc_{frame} with storage {SWORD_STORAGE} arc"
                    for frame in range(1, 4)))


def build_damage_events(pack):
    pack.json("data/rimvisuals/advancement/combat_more/damage_taken.json", {
        "criteria": {"hurt": {"trigger": "minecraft:entity_hurt_player", "conditions": {
            "player": {"nbt": '{Tags:["rv.fx_link"]}'},
            "damage": {"blocked": False, "taken": {"min": 0.001}},
        }}},
        "rewards": {"function": "rimvisuals:combat_more/hurt"},
    })
    pack.function("combat_more/hurt",
                  "advancement revoke @s only rimvisuals:combat_more/damage_taken",
                  "execute unless entity @s[tag=rv.fx_link] run return 0",
                  "execute if entity @s[tag=!rv.damage_tint_on,tag=!rv.notice_on] run return 0",
                  "execute unless score @s rv.fx_leave = @s rv.fx_join run return 0",
                  "scoreboard players operation @s rv.hurt_at = #melee_time rv.var")
    pack.function("combat_more/tick",
                  "scoreboard players operation #combat_prev_tick rv.var = #melee_time rv.var",
                  "scoreboard players remove #combat_prev_tick rv.var 1",
                  "execute as @a[tag=rv.fx_link,gamemode=!spectator] unless entity @s[tag=!rv.damage_tint_on,tag=!rv.notice_on] run function rimvisuals:combat_more/damage_sample")
    pack.function("combat_more/damage_sample",
                  "execute store result score #combat_health rv.var run data get entity @s Health 10",
                  "execute if score @s rv.damage_at = #combat_prev_tick rv.var if score @s rv.hurt_at = #combat_prev_tick rv.var if score @s rv.damage_hp > #combat_health rv.var run function rimvisuals:combat_more/damage_send",
                  "scoreboard players operation @s rv.damage_hp = #combat_health rv.var",
                  "scoreboard players operation @s rv.damage_at = #melee_time rv.var")
    pack.function("combat_more/damage_send",
                  "scoreboard players operation #combat_damage rv.var = @s rv.damage_hp",
                  "scoreboard players operation #combat_damage rv.var -= #combat_health rv.var",
                  "scoreboard players operation #combat_hp_wire rv.var = #combat_health rv.var",
                  "execute if score #combat_damage rv.var matches 2001.. run scoreboard players set #combat_damage rv.var 2000",
                  "execute if score #combat_hp_wire rv.var matches 2001.. run scoreboard players set #combat_hp_wire rv.var 2000",
                  event_line("DMG", "#combat_damage", "#combat_hp_wire"))


def build_explosion_effects(pack):
    pack.json("data/rimvisuals/tags/entity_type/tnt_blast_sources.json", {
        "values": ["minecraft:tnt", "minecraft:tnt_minecart"],
    })
    pack.function("combat_more/explosion_tick",
                  "execute as @e[type=minecraft:marker,tag=rv.blast_wave,distance=0..] at @s run function rimvisuals:combat_more/wave_tick",
                  "scoreboard players set #combat_tnt_rule rv.var 0",
                  "execute if entity @a[tag=rv.explosion_effects_on,gamemode=!spectator,distance=0..] store result score #combat_tnt_rule rv.var run gamerule minecraft:tnt_explodes",
                  "execute as @e[type=minecraft:marker,tag=rv.blast_probe,distance=0..] at @s run function rimvisuals:combat_more/blast_check",
                  "execute if score #combat_tnt_rule rv.var matches 1 run function rimvisuals:combat_more/explosion_observe")
    pack.function("combat_more/explosion_observe",
                  "scoreboard players set #combat_blast_budget rv.var 8",
                  f"execute as @e[type=#rimvisuals:tnt_blast_sources,distance=0..] at @s if score #combat_blast_budget rv.var matches 1.. if entity {BLAST_VIEWERS} run function rimvisuals:combat_more/blast_watch")
    # The last fuse tick is sampled before entities tick. Confirm on the next pack tick.
    pack.function("combat_more/blast_check",
                  "execute unless score #combat_tnt_rule rv.var matches 1 run return run kill @s",
                  "execute unless score @s rv.timer = #combat_prev_tick rv.var run return run kill @s",
                  f"execute unless entity {BLAST_VIEWERS} run return run kill @s",
                  "scoreboard players operation #combat_blast_id rv.id = @s rv.id",
                  "scoreboard players set #combat_blast_alive rv.var 0",
                  "execute as @e[type=#rimvisuals:tnt_blast_sources,tag=rv.blast_tracked,distance=0..] if score @s rv.id = #combat_blast_id rv.id run scoreboard players set #combat_blast_alive rv.var 1",
                  "execute if score #combat_blast_alive rv.var matches 1 run return run kill @s",
                  "tag @s remove rv.blast_probe",
                  "tag @s add rv.blast_wave",
                  "scoreboard players set @s rv.age 0",
                  f"particle minecraft:flame ~ ~0.21 ~ .29 .17 .29 .09 12 force {BLAST_VIEWERS}",
                  "function rimvisuals:combat_more/wave_0")
    pack.function("combat_more/blast_watch",
                  "execute store success score #combat_fuse_read rv.var store result score #combat_fuse rv.var run data get entity @s fuse",
                  "execute unless score #combat_fuse_read rv.var matches 1 run return 0",
                  "execute if entity @s[type=minecraft:tnt] unless score #combat_fuse rv.var matches ..1 run return 0",
                  "execute if entity @s[type=minecraft:tnt_minecart] unless score #combat_fuse rv.var matches 0 run return 0",
                  "scoreboard players remove #combat_blast_budget rv.var 1",
                  "execute unless score @s rv.id matches 1.. run function rimvisuals:player/id",
                  "tag @s add rv.blast_tracked",
                  "scoreboard players operation #combat_blast_id rv.id = @s rv.id",
                  "execute positioned ~ ~0.18 ~ summon minecraft:marker run function rimvisuals:combat_more/blast_probe")
    pack.function("combat_more/blast_probe",
                  "tag @s add rv.blast_probe",
                  "scoreboard players operation @s rv.id = #combat_blast_id rv.id",
                  "scoreboard players operation @s rv.timer = #melee_time rv.var")

    frames = (
        (0, .76, (.99, .77, .34), 1.11, 12),
        (2, 1.31, (.99, .62, .27), .93, 16),
        (4, 2.04, (.97, .48, .22), .75, 18),
        (7, 2.77, (.82, .34, .16), .48, 20),
    )
    for age, radius, hue, scale, count in frames:
        dust = f"minecraft:dust{{color:[{hue[0]},{hue[1]},{hue[2]}],scale:{scale}}}"
        pack.function(f"combat_more/wave_{age}", *(
            f"particle {dust} ~{radius * math.cos(theta):.3f} ~ ~{radius * math.sin(theta):.3f} 0 0 0 0 1 force {BLAST_VIEWERS}"
            for theta in (math.tau * index / count for index in range(count))
        ))
    pack.function("combat_more/wave_tick",
                  f"execute unless entity {BLAST_VIEWERS} run return run kill @s",
                  "scoreboard players add @s rv.age 1",
                  *(f"execute if score @s rv.age matches {age} run function rimvisuals:combat_more/wave_{age}"
                    for age, *_ in frames[1:]),
                  "execute if score @s rv.age matches 9.. run kill @s")
