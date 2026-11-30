"""Private linked-overlay snapshots for the vanilla crosshair target."""

import json


STORAGE = 'rimvisuals:target_wire'
PREFIX = 'RIMVISUALS FX 1 TGT '
VIEWER_TAGS = 'gamemode=!spectator,tag=rv.fx_link,tag=rv.health_on'
VIEWER = f'@a[{VIEWER_TAGS},limit=1]'
AIM_VIEWER = f'@a[{VIEWER_TAGS},tag=rv.watch_source,limit=1]'
CLEAR = json.dumps({'text': PREFIX + 'OFF', 'color': 'dark_gray'}, separators=(',', ':'))

# Registry IDs only. These selectors never resolve names, player profiles, or custom entity data.
LIVING_TYPES = tuple('''
    allay armadillo armor_stand axolotl bat bee blaze bogged breeze camel camel_husk cat cave_spider
    chicken cod copper_golem cow creaking creeper dolphin donkey drowned elder_guardian ender_dragon
    enderman endermite evoker fox frog ghast giant glow_squid goat guardian happy_ghast hoglin horse
    husk illusioner iron_golem llama magma_cube mannequin mooshroom mule nautilus ocelot panda parched
    parrot phantom pig piglin piglin_brute pillager polar_bear pufferfish rabbit ravager salmon sheep
    shulker silverfish skeleton skeleton_horse slime sniffer snow_golem spider squid stray strider tadpole
    trader_llama tropical_fish turtle vex villager vindicator wandering_trader warden witch wither
    wither_skeleton wolf zoglin zombie zombie_horse zombie_nautilus zombie_villager zombified_piglin
'''.split())


def type_tree(pack, living, path='root'):
    function = f'target_wire/type/{path}'
    if len(living) == 1:
        kind = f'minecraft:{living[0]}'
        pack.function(function,
                      f'execute if entity @s[type={kind}] run data modify storage {STORAGE} next.id set value "{kind}"')
        return function, kind
    tag = f'target_wire/{path}'
    middle = len(living) // 2
    front, front_tag = type_tree(pack, living[:middle], path + 'a')
    back, back_tag = type_tree(pack, living[middle:], path + 'b')
    pack.json(f'data/rimvisuals/tags/entity_type/{tag}.json', {'values': [front_tag, back_tag]})
    pack.function(function,
                  f'execute if entity @s[type={front_tag}] run return run function rimvisuals:{front}',
                  f'function rimvisuals:{back}')
    return function, f'#rimvisuals:{tag}'


def build_target_wire(pack):
    kind, _ = type_tree(pack, LIVING_TYPES)
    pack.function('target_wire/tick',
                  'execute if score #rv_tgtwire_wait rv.var matches 1.. run scoreboard players remove #rv_tgtwire_wait rv.var 1',
                  'execute unless score #rv_tgtwire_owner rv.var matches 1.. run return 0',
                  f'execute unless entity {VIEWER} run return run function rimvisuals:target_wire/invalidate',
                  'execute store result score #rv_tgtwire_players rv.var if entity @a',
                  'execute unless score #rv_tgtwire_players rv.var matches 1 run return run function rimvisuals:target_wire/invalidate',
                  'scoreboard players remove #rv_tgtwire_lease rv.var 1',
                  'execute if score #rv_tgtwire_lease rv.var matches ..0 run function rimvisuals:target_wire/invalidate')
    pack.function('target_wire/lost',
                  'execute if score @s rv.id = #rv_tgtwire_owner rv.var run function rimvisuals:target_wire/invalidate')
    pack.function('target_wire/relink',
                  f'execute if data storage {STORAGE} latest run data remove storage {STORAGE} latest',
                  f'execute if data storage {STORAGE} next run data remove storage {STORAGE} next')
    pack.function('target_wire/reset',
                  'function rimvisuals:target_wire/relink',
                  'scoreboard players set #rv_tgtwire_owner rv.var 0',
                  'scoreboard players set #rv_tgtwire_lease rv.var 0')
    pack.function('target_wire/invalidate',
                  'execute unless score #rv_tgtwire_owner rv.var matches 1.. run return 0',
                  'execute as @a[tag=rv.fx_link] if score @s rv.id = #rv_tgtwire_owner rv.var '
                  'if score @s rv.fx_leave = #rv_tgtwire_leave rv.var if score @s rv.fx_leave = @s rv.fx_join '
                  f'run tellraw @s {CLEAR}',
                  'function rimvisuals:target_wire/reset')

    # Called as the aim candidate and before health_read converts the raw tenth-unit scores.
    pack.function('target_wire/observe',
                  f'execute unless entity {AIM_VIEWER} run return 0',
                  f'execute unless score {AIM_VIEWER} rv.fx_leave = {AIM_VIEWER} rv.fx_join run return 0',
                  'execute store result score #rv_tgtwire_players rv.var if entity @a',
                  'execute unless score #rv_tgtwire_players rv.var matches 1 run return 0',
                  'execute if entity @s[type=minecraft:player] run return 0',
                  'execute if data entity @s {Health:0.0f} run return 0',
                  'execute unless score #health10 rv.var matches 0..10240 run return 0',
                  'execute unless score #max10 rv.var matches 1..10240 run return 0',
                  'scoreboard players set #rv_tgtwire_lease rv.var 13',
                  'execute if score #rv_tgtwire_wait rv.var matches 1.. run return 0',
                  'function rimvisuals:target_wire/collect')
    pack.function('target_wire/collect',
                  'scoreboard players set #rv_tgtwire_wait rv.var 10',
                  f'data modify storage {STORAGE} next set value {{id:"unknown"}}',
                  f'function rimvisuals:{kind}',
                  'scoreboard players operation #rv_tgtwire_dist rv.var = #hud_range rv.var',
                  'scoreboard players operation #rv_tgtwire_dist rv.var *= #ten rv.var',
                  'scoreboard players operation #rv_tgtwire_dist rv.var += #hud_range_tail rv.var',
                  *(f'execute store result storage {STORAGE} next.{field} int 1 run scoreboard players get #{value} rv.var'
                    for field, value in (('hp', 'health10'), ('max', 'max10'), ('distance', 'rv_tgtwire_dist'))),
                  *(f'execute store result storage {STORAGE} next.{axis} int 1 run data get entity @s Pos[{index}]'
                    for index, axis in enumerate('xyz')),
                  'function rimvisuals:target_wire/publish',
                  f'data remove storage {STORAGE} next')
    pack.function('target_wire/publish',
                  'scoreboard players set #rv_tgtwire_changed rv.var 0',
                  f'execute store success score #rv_tgtwire_changed rv.var run data modify storage {STORAGE} latest set from storage {STORAGE} next',
                  f'execute if score #rv_tgtwire_changed rv.var matches 1 as {AIM_VIEWER} run function rimvisuals:target_wire/to_viewer')
    pack.function('target_wire/to_viewer',
                  'execute unless score @s rv.id matches 1.. run function rimvisuals:player/id',
                  'execute unless score @s rv.id matches 1.. run return 0',
                  'scoreboard players operation #rv_tgtwire_owner rv.var = @s rv.id',
                  'scoreboard players operation #rv_tgtwire_leave rv.var = @s rv.fx_leave',
                  f'function rimvisuals:target_wire/send with storage {STORAGE} latest')
    wire = PREFIX + '$(id) $(hp) $(max) $(distance) $(x) $(y) $(z)'
    pack.function('target_wire/send', '$tellraw @s ' + json.dumps({'text': wire, 'color': 'dark_gray'}, separators=(',', ':')))
