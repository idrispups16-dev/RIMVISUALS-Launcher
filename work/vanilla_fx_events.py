"""Private visual state sent to the overlay after the player links a world."""

import json


def event_line(name, *scores):
    parts = [{"text": f"RIMVISUALS FX 1 {name} ", "color": "dark_gray"}]
    for index, score in enumerate(scores):
        if index:
            parts.append({"text": " "})
        parts.append({"score": {"name": score, "objective": "rv.var"}})
    return "tellraw @s " + json.dumps(parts, separators=(",", ":"))


def build_visual_events(pack):
    pack.function("events/link",
                  "scoreboard players add @s rv.fx_leave 0",
                  "scoreboard players operation @s rv.fx_join = @s rv.fx_leave",
                  "tag @s add rv.fx_link",
                  "scoreboard players set @s rv.abs_sent -1",
                  "scoreboard players set @s rv.amb_sent -1",
                  "scoreboard players set @s rv.mods_sent -1",
                  "scoreboard players set @s rv.modx_sent -1",
                  "function rimvisuals:inventory_wire/relink",
                  "function rimvisuals:target_wire/relink",
                  "function rimvisuals:events/absorption",
                  "function rimvisuals:events/ambience",
                  "function rimvisuals:events/modules",
                  "function rimvisuals:events/world_modules",
                  "function rimvisuals:tune_wire/send")
    pack.function("events/tick",
                  "execute as @a[tag=rv.fx_link] unless score @s rv.fx_leave = @s rv.fx_join run tag @s remove rv.fx_link",
                  "execute if score #clock rv.var matches 0 as @a[tag=rv.fx_link] run function rimvisuals:events/absorption",
                  "execute if score #clock rv.var matches 0 as @a[tag=rv.fx_link] run function rimvisuals:events/ambience",
                  "execute if score #clock rv.var matches 0 as @a[tag=rv.fx_link] run function rimvisuals:events/modules",
                  "execute if score #clock rv.var matches 0 as @a[tag=rv.fx_link] run function rimvisuals:events/world_modules")
    pack.function("events/modules", "function rimvisuals:controls/encode_modules",
                  "execute unless score @s rv.mods_sent = #module_flags rv.var run function rimvisuals:events/send_modules")
    pack.function("events/send_modules", "scoreboard players operation @s rv.mods_sent = #module_flags rv.var",
                  event_line("MOD", "#module_flags"))
    pack.function("events/world_modules", "function rimvisuals:controls/encode_world_modules",
                  "execute unless score @s rv.modx_sent = #world_modules rv.var run function rimvisuals:events/send_world_modules")
    pack.function("events/send_world_modules", "scoreboard players operation @s rv.modx_sent = #world_modules rv.var",
                  event_line("MODX", "#world_modules"))
    pack.function("events/ambience", "function rimvisuals:controls/encode_winter",
                  "execute unless score @s rv.amb_sent = #winter_flags rv.var run function rimvisuals:events/send_ambience")
    pack.function("events/send_ambience", "scoreboard players operation @s rv.amb_sent = #winter_flags rv.var",
                  event_line("AMB", "#winter_flags"))
    pack.function("events/absorption",
                  "scoreboard players set #absorption rv.var 0",
                  "execute store result score #absorption rv.var run data get entity @s AbsorptionAmount 10",
                  "execute if score #absorption rv.var matches 2001.. run scoreboard players set #absorption rv.var 2000",
                  "execute unless score @s rv.abs_sent = #absorption rv.var run function rimvisuals:events/send_absorption")
    pack.function("events/send_absorption", "scoreboard players operation @s rv.abs_sent = #absorption rv.var",
                  event_line("ABS", "#absorption"))
    pack.function("events/totem", event_line("TOTEM", "#totem_size", "#totem_fade", "#totem_scale", "#totem_motion"))
