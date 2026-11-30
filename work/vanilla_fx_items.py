"""Short vanilla animations tied to totem activation and apple consumption."""

from vanilla_fx_tnt_timer import build_tnt_timer_world


TOTEM_END = 38


def item_effect_objectives():
    yield 'rv.tnt_labeled', 'dummy'
    for suffix in ('fade_at', 'final', 'shrink_at'):
        yield f'rv.tot_{suffix}', 'dummy'


def build_item_effects(pack, transform, paint_ring):
    apple = {"item": {"items": ["minecraft:golden_apple", "minecraft:enchanted_golden_apple"]}}
    for effect, trigger, conditions in (("totem", "used_totem", {}), ("apple", "consume_item", apple)):
        pack.json(f"data/rimvisuals/advancement/{effect}.json", {
            "criteria": {"activate": {"trigger": f"minecraft:{trigger}", "conditions": conditions}},
            "rewards": {"function": f"rimvisuals:items/{effect}_event"},
        })
        notice = ("execute if entity @s[tag=rv.notice_on] run function rimvisuals:notices/totem",) if effect == 'totem' else ()
        pack.function(f"items/{effect}_event", f"advancement revoke @s only rimvisuals:{effect}", *notice,
                      f"execute at @s unless entity @s[tag=rv.no_{effect}] run function rimvisuals:items/{effect}")

    item = f'{{billboard:"vertical",item_display:"none",item:{{id:"minecraft:totem_of_undying",count:1}},brightness:{{block:15,sky:15}},view_range:1.0f,transformation:{transform(.08,(0,.15,0),-12)}}}'
    pack.function("items/totem",
                  "execute if entity @s[tag=rv.no_tf,tag=rv.no_ts] run return 0",
                  "function rimvisuals:tune/totem_prepare",
                  "scoreboard players set #totem_size rv.var 2",
                  "execute if score @s rv.tot_size matches 1..3 run scoreboard players operation #totem_size rv.var = @s rv.tot_size",
                  "scoreboard players set #totem_fade rv.var 0", "scoreboard players set #totem_scale rv.var 0",
                  "execute unless entity @s[tag=rv.no_tf] run scoreboard players set #totem_fade rv.var 1",
                  "execute unless entity @s[tag=rv.no_ts] run scoreboard players set #totem_scale rv.var 1",
                  "execute if entity @s[tag=rv.fx_link] run function rimvisuals:events/totem",
                  "execute summon minecraft:item_display run function rimvisuals:items/totem_start")
    pack.function("items/totem_start", "tag @s add rv.totem", "scoreboard players set @s rv.age 0",
                  "execute if score #totem_fade rv.var matches 1 run tag @s add rv.tot_fade",
                  "execute if score #totem_scale rv.var matches 1 run tag @s add rv.tot_scale",
                  "scoreboard players operation @s rv.tot_size = #totem_size rv.var",
                  *(f'scoreboard players operation @s rv.tot_{suffix} = #totem_{suffix} rv.var'
                    for suffix in ('fade_at', 'final', 'shrink_at')),
                  f"data merge entity @s {item}",
                  "particle minecraft:totem_of_undying ~ ~0.8 ~ 0.32 0.28 0.32 0.15 15 normal @a[distance=..32]")
    keyframes = ((1,9,.82,.95,11), (11,10,.82,1.13,-5))
    moves = []
    for tick, duration, base, height, angle in keyframes:
        fixed = transform(base,(0,height,0),angle)
        moves.append(f'execute if score @s rv.age matches {tick} unless entity @s[tag=rv.tot_scale] run data merge entity @s {{start_interpolation:0,interpolation_duration:{duration},transformation:{fixed}}}')
        for index, multiplier in enumerate((.66, 1, 1.45), 1):
            scaled = transform(base * multiplier, (0,height,0), angle)
            moves.append(f'execute if score @s rv.age matches {tick} if entity @s[tag=rv.tot_scale,scores={{rv.tot_size={index}}}] run data merge entity @s {{start_interpolation:0,interpolation_duration:{duration},transformation:{scaled}}}')
    exit_pose = transform(.82,(0,1.72,0),23)
    moves.append(f'execute if score @s rv.age matches 24 unless entity @s[tag=rv.tot_scale] run data merge entity @s {{start_interpolation:0,interpolation_duration:12,transformation:{exit_pose}}}')
    for index, multiplier in enumerate((.66, 1, 1.45), 1):
        exit_pose = transform(.82 * multiplier, (0,1.72,0),23)
        moves.append(f'execute if entity @s[tag=rv.tot_scale,scores={{rv.age=24,rv.tot_size={index},rv.tot_shrink_at=0}}] run data merge entity @s {{start_interpolation:0,interpolation_duration:12,transformation:{exit_pose}}}')
    shrink_pose = transform(.04,(0,1.72,0),23)
    for begin in (16,24,30):
        moves.append(f'execute if entity @s[tag=rv.tot_scale,scores={{rv.age={begin},rv.tot_shrink_at={begin}}}] run data merge entity @s {{start_interpolation:0,interpolation_duration:{TOTEM_END-2-begin},transformation:{shrink_pose}}}')
    dissolve = []
    for begin in (16,24,30):
        for final, last_stage in ((1, 4), (2, 3), (3, 2)):
            for index in range(last_stage):
                age = begin + round(index * (TOTEM_END - begin) / last_stage)
                dissolve.append(f'execute if entity @s[tag=rv.tot_fade,scores={{rv.age={age},rv.tot_fade_at={begin},rv.tot_final={final}}}] run data modify entity @s item.components."minecraft:item_model" set value "rimvisuals:totem_echo_{index+1}"')
    pack.function("items/totem_tick", "scoreboard players add @s rv.age 1",
                  *moves, *dissolve,
                  "execute if score @s rv.age matches 14 run particle minecraft:totem_of_undying ~ ~1.15 ~ 0.32 0.23 0.32 0.08 11 normal @a[distance=..32]",
                  f"execute if score @s rv.age matches {TOTEM_END}.. run kill @s")

    pack.function("items/apple", "execute summon minecraft:marker run function rimvisuals:items/apple_start")
    pack.function("items/apple_start", "tag @s add rv.apple", "scoreboard players set @s rv.age 0",
                  "particle minecraft:dust{color:[1.0,0.76,0.34],scale:0.82} ~ ~0.8 ~ 0.40 0.28 0.40 0.06 17 normal @a[distance=..32]")
    commands = []
    for tick, radius, size, count in ((1,.41,.87,16),(4,.71,.76,22),(8,1.01,.64,23),(12,1.28,.49,21),(16,1.48,.31,17)):
        pack.function(f"items/apple_{tick}", *paint_ring(radius,(1,.72,.28),size,count))
        commands.append(f"execute if score @s rv.age matches {tick} positioned ~ ~0.11 ~ run function rimvisuals:items/apple_{tick}")
    pack.function("items/apple_tick", "scoreboard players add @s rv.age 1", *commands,
                  "execute if score @s rv.age matches 18.. run kill @s")

    build_tnt_timer_world(pack)
