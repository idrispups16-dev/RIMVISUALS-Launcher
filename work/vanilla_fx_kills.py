"""Keep a bounded snapshot of nearby victims for the vanilla kill trigger."""

KILL_SLOTS = 32
DIMENSIONS = ("overworld", "the_nether", "the_end")


def kill_tag(tag):
    return {"condition": "minecraft:entity_properties", "entity": "this",
            "predicate": {"nbt": f'{{Tags:["{tag}"]}}'}}


def build_kill_cache(pack):
    for slot in range(KILL_SLOTS):
        name = f"reaper_cache_{slot}"
        pack.json(f"data/rimvisuals/advancement/{name}.json", {
            "criteria": {"kill": {"trigger": "minecraft:player_killed_entity",
                                   "conditions": {"entity": [kill_tag(f"rv.k{slot}")]}}},
            "rewards": {"function": f"rimvisuals:reaper/cache_event_{slot}"},
        })
        pack.function(f"reaper/cache_event_{slot}", f"advancement revoke @s only rimvisuals:{name}",
                      "execute if entity @s[tag=rv.no_kill] run return 0",
                      "scoreboard players add #kills rv.var 1",
                      f"execute at @s if data storage rimvisuals:kill_positions s{slot} run return run function rimvisuals:reaper/cache_use with storage rimvisuals:kill_positions s{slot}",
                      "execute at @s run function rimvisuals:reaper/start")

    pack.function("reaper/cache_tick",
                  "scoreboard players set #kill_slots rv.var 0",
                  *(f"execute in minecraft:{dimension} run function rimvisuals:reaper/cache_dimension" for dimension in DIMENSIONS))
    pack.function("reaper/cache_dimension",
                  "execute as @e[tag=rv.kill_cache,distance=0..] run function rimvisuals:reaper/cache_clear",
                  "execute as @a[distance=0..,gamemode=!spectator,tag=!rv.no_kill] at @s run function rimvisuals:reaper/cache_scan")
    pack.function("reaper/cache_scan",
                  "execute as @e[distance=0.25..52,type=!minecraft:item,type=!minecraft:marker,type=!minecraft:item_display,type=!minecraft:text_display,tag=!rv.kill_cache,sort=nearest,limit=40] if score #kill_slots rv.var matches ..31 if data entity @s Health at @s run function rimvisuals:reaper/cache_track")
    pack.function("reaper/cache_track",
                  "scoreboard players operation @s rv.kill_slot = #kill_slots rv.var",
                  "execute store result storage rimvisuals:kill_access slot int 1 run scoreboard players get @s rv.kill_slot",
                  "function rimvisuals:reaper/cache_target with storage rimvisuals:kill_access",
                  "scoreboard players add #kill_slots rv.var 1")
    pack.function("reaper/cache_target", "$tag @s add rv.k$(slot)", "tag @s add rv.kill_cache",
                  *(f"$data modify storage rimvisuals:kill_positions s$(slot).{axis} set from entity @s Pos[{index}]"
                    for index, axis in enumerate("xyz")),
                  *(f'$execute if dimension minecraft:{dimension} run data modify storage rimvisuals:kill_positions s$(slot).dimension set value "minecraft:{dimension}"'
                    for dimension in DIMENSIONS))
    pack.function("reaper/cache_clear",
                  "execute store result storage rimvisuals:kill_access slot int 1 run scoreboard players get @s rv.kill_slot",
                  "function rimvisuals:reaper/cache_clear_slot with storage rimvisuals:kill_access",
                  "tag @s remove rv.kill_cache",
                  "scoreboard players reset @s rv.kill_slot")
    pack.function("reaper/cache_clear_slot", "$tag @s remove rv.k$(slot)")
    pack.function("reaper/cache_use",
                  "$execute if dimension $(dimension) positioned $(x) $(y) $(z) if entity @s[distance=..60] facing entity @s feet rotated ~ 0 run return run function rimvisuals:reaper/place",
                  "function rimvisuals:reaper/start")
