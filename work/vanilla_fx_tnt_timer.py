"""Read the native fuse shared by the TNT world labels and the TNT HUD."""


TNT_TYPES = "#rimvisuals:tnt_blast_sources"
# Unprimed vanilla minecarts save an integer fuse of -1. The reader also
# rejects missing and negative values before anything is drawn.
PRIMED_TNT = f"type={TNT_TYPES},nbt=!{{fuse:-1}}"
TNT_LABEL_LIMIT = 16
TNT_NAME = "TNT"
TNT_CART_NAME = "Вагонетка с TNT"


def build_tnt_timer_world(pack):
    pack.function("tnt_timer/rule",
                  "execute store result score #timer_tnt_enabled rv.var run gamerule minecraft:tnt_explodes")
    pack.function("tnt_timer/read",
                  f"execute unless entity @s[type={TNT_TYPES}] run return 0",
                  "execute store success score #timer_tnt_read rv.var store result score #timer_tnt_ticks rv.var run data get entity @s fuse",
                  "execute unless score #timer_tnt_read rv.var matches 1 run return 0",
                  "execute unless score #timer_tnt_ticks rv.var matches 0.. run return 0",
                  "scoreboard players set #timer_tnt_cart rv.var 0",
                  "execute if entity @s[type=minecraft:tnt_minecart] run scoreboard players set #timer_tnt_cart rv.var 1",
                  # Primed TNT explodes when it decrements to zero. A cart
                  # remains at zero until its next entity tick.
                  "execute if score #timer_tnt_cart rv.var matches 1 if score #timer_tnt_ticks rv.var matches ..2147483646 run scoreboard players add #timer_tnt_ticks rv.var 1",
                  "execute if score #timer_tnt_ticks rv.var matches 0 run scoreboard players set #timer_tnt_ticks rv.var 1",
                  "return 1")

    labels = "@e[type=minecraft:text_display,tag=rv.tnt_label,distance=0..]"
    pack.function("items/tnt_dimension",
                  "function rimvisuals:tnt_timer/rule",
                  f"execute unless score #timer_tnt_enabled rv.var matches 1 run return run kill {labels}",
                  f"scoreboard players set #timer_tnt_budget rv.var {TNT_LABEL_LIMIT}",
                  "execute as @a[tag=!rv.no_tnt,gamemode=!spectator,distance=0..,sort=random,limit=8] at @s run function rimvisuals:items/tnt_near",
                  f"scoreboard players add {labels} rv.age 1",
                  "kill @e[type=minecraft:text_display,tag=rv.tnt_label,distance=0..,scores={rv.age=4..}]")
    pack.function("items/tnt_near",
                  "execute unless score #timer_tnt_budget rv.var matches 1.. run return 0",
                  f"execute as @e[{PRIMED_TNT},distance=..32,sort=nearest,limit={TNT_LABEL_LIMIT}] at @s run function rimvisuals:items/tnt")
    pack.function("items/tnt",
                  "execute unless score #timer_tnt_budget rv.var matches 1.. run return 0",
                  "execute if score @s rv.tnt_labeled = #melee_time rv.var run return 0",
                  "execute unless function rimvisuals:tnt_timer/read run return 0",
                  "scoreboard players operation @s rv.tnt_labeled = #melee_time rv.var",
                  "scoreboard players remove #timer_tnt_budget rv.var 1",
                  "execute unless score @s rv.id matches 1.. run function rimvisuals:player/id",
                  "scoreboard players operation #tnt_owner rv.id = @s rv.id",
                  "scoreboard players operation #tnt_seconds rv.var = #timer_tnt_ticks rv.var",
                  "scoreboard players remove #tnt_seconds rv.var 1",
                  "scoreboard players operation #tnt_seconds rv.var /= #twenty rv.var",
                  "scoreboard players add #tnt_seconds rv.var 1",
                  "scoreboard players set #tnt_found rv.var 0",
                  "execute positioned ~ ~1.16 ~ as @e[type=minecraft:text_display,tag=rv.tnt_label,distance=..8] if score @s rv.id = #tnt_owner rv.id run function rimvisuals:items/tnt_follow",
                  "execute if score #tnt_found rv.var matches 0 positioned ~ ~1.16 ~ summon minecraft:text_display run function rimvisuals:items/tnt_spawn")
    pack.function("items/tnt_spawn", "tag @s add rv.tnt_label",
                  "scoreboard players operation @s rv.id = #tnt_owner rv.id",
                  'data merge entity @s {billboard:"center",background:1073741824,shadow:1b,view_range:1.0f,teleport_duration:1}',
                  "function rimvisuals:items/tnt_follow")
    pack.function("items/tnt_follow", "scoreboard players set #tnt_found rv.var 1",
                  "scoreboard players set @s rv.age 0",
                  "tp @s ~ ~ ~",
                  "execute unless score @s rv.timer = #tnt_seconds rv.var run function rimvisuals:items/tnt_update")
    pack.function("items/tnt_update", "scoreboard players operation @s rv.timer = #tnt_seconds rv.var",
                  "execute store result storage rimvisuals:tnt seconds int 1 run scoreboard players get @s rv.timer",
                  f'data modify storage rimvisuals:tnt kind set value "{TNT_NAME}"',
                  f'execute if score #timer_tnt_cart rv.var matches 1 run data modify storage rimvisuals:tnt kind set value "{TNT_CART_NAME}"',
                  "function rimvisuals:items/tnt_label with storage rimvisuals:tnt")
    pack.function("items/tnt_label", '$data modify entity @s text set value {text:"$(kind) · $(seconds) с",color:"gold"}')
