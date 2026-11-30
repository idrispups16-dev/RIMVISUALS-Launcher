"""Small vanilla status indicators sharing one action bar per player."""

import json

from vanilla_fx_tnt_timer import PRIMED_TNT, TNT_CART_NAME, TNT_NAME

EXTRA_HUD = (
    ('speed_hud', 'Speed HUD', 'player_hud/speed'), ('armor_hud', 'Armor HUD', 'player_hud/armor'),
    ('potion_hud', 'Potion HUD', 'player_hud/potion'), ('inventory_hud', 'Inventory HUD', 'player_hud/inventory'),
    ('cooldowns', 'Cooldowns', 'cooldowns/hud'), ('notice', 'Notifications', 'notices/hud'),
    ('marks', 'Local Markers', 'markers/hud'),
)


def score(name, objective='rv.var'):
    return {'score': {'name': name, 'objective': objective}}


def append(*parts):
    text = {'text': '', 'extra': [{'text': '   '}, *parts]}
    return 'data modify storage rimvisuals:hud parts append value ' + json.dumps(text, ensure_ascii=False, separators=(',', ':'))


def segment(label, color, *values):
    return append({'text': label, 'color': color}, *values)


def range_tree(pack, path, receiver_tag, low, high, units):
    node = f'{path}_{low}_{high}'
    if low == high:
        pack.function(node, f'scoreboard players set #hud_range rv.var {low}')
        return node
    middle = (low + high) // 2
    near = range_tree(pack, path, receiver_tag, low, middle, units)
    far = range_tree(pack, path, receiver_tag, middle + 1, high, units)
    pack.function(node,
                  f'execute if entity @e[tag={receiver_tag},distance=..{middle / units:.2f}] run return run function rimvisuals:{near}',
                  f'function rimvisuals:{far}')
    return node


def build_hud(pack):
    enabled = ('totem_hud_on', 'sat_hud_on', 'low_hp_on', 'compass_on', 'health_visible', 'tnt_hud_on', 'xyz_hud_on',
               *(f'{key}_on' for key, _, _ in EXTRA_HUD))
    none = ','.join(f'tag=!rv.{flag}' for flag in enabled)
    pack.function('hud/tick',
                  f'execute if entity @s[{none}] run return run function rimvisuals:hud/clear',
                  'data modify storage rimvisuals:hud parts set value [{text:""}]',
                  'execute if entity @s[tag=rv.compass_on] run function rimvisuals:hud/compass',
                  'execute if entity @s[tag=rv.xyz_hud_on] run function rimvisuals:hud/coordinates',
                  'execute if entity @s[tag=rv.health_visible,tag=rv.health_on] run function rimvisuals:hud/target',
                  'execute if entity @s[tag=rv.tnt_hud_on] run function rimvisuals:hud/tnt',
                  'execute if entity @s[tag=rv.totem_hud_on] run function rimvisuals:hud/totems',
                  'execute if entity @s[tag=rv.sat_hud_on] run function rimvisuals:hud/saturation',
                  'execute if entity @s[tag=rv.low_hp_on] run function rimvisuals:hud/low_health',
                  *(f'execute if entity @s[tag=rv.{key}_on] run function rimvisuals:{path}' for key, _, path in EXTRA_HUD),
                  'execute unless data storage rimvisuals:hud parts[1] run return run function rimvisuals:hud/clear',
                  'tag @s add rv.hud_active',
                  'function rimvisuals:hud/show with storage rimvisuals:hud')
    pack.function('hud/show', '$title @s actionbar $(parts)')
    pack.function('hud/clear',
                  'execute if entity @s[tag=rv.hud_active] run title @s actionbar {"text":""}',
                  'tag @s remove rv.hud_active')
    pack.function('hud/target', append({'selector':'@e[tag=rv.aim_candidate,limit=1]', 'color':'aqua'},
                                       {'text':' · '}, score('@s','rv.target_hp'), {'text': '.'},
                                       score('@s','rv.target_frac'), {'text': ' / '}, score('@s','rv.target_max'),
                                       {'text': ' ♥ · '}, score('@s','rv.target_near'), {'text':'.'},
                                       score('@s','rv.target_rem'), {'text':' м'}))
    target_range = range_tree(pack, 'hud/target_range', 'rv.watch_source', 0, 50, 10)
    pack.function('hud/target_distance', f'function rimvisuals:{target_range}',
                  'scoreboard players operation #hud_range_tail rv.var = #hud_range rv.var',
                  'scoreboard players operation #hud_range_tail rv.var %= #ten rv.var',
                  'scoreboard players operation #hud_range rv.var /= #ten rv.var')

    tnt_range = range_tree(pack, 'hud/tnt_range', 'rv.hud_viewer', 0, 32, 1)
    pack.function('hud/tnt', 'scoreboard players set #hud_fuse rv.var 0',
                  'function rimvisuals:tnt_timer/rule',
                  'execute unless score #timer_tnt_enabled rv.var matches 1 run return 0',
                  'tag @s add rv.hud_viewer',
                  f'execute as @e[{PRIMED_TNT},distance=..32,sort=nearest,limit=16] at @s run function rimvisuals:hud/tnt_read',
                  'tag @s remove rv.hud_viewer',
                  'execute if score #hud_fuse rv.var matches 1.. run function rimvisuals:hud/tnt_line')
    pack.function('hud/tnt_read',
                  'execute if score #hud_fuse rv.var matches 1.. run return 0',
                  'execute unless function rimvisuals:tnt_timer/read run return 0',
                  'scoreboard players operation #hud_fuse rv.var = #timer_tnt_ticks rv.var',
                  f'function rimvisuals:{tnt_range}')
    fuse_text = (score('#hud_fuse'), {'text':'.'}, score('#hud_fuse_tail'),
                 {'text':' с · '}, score('#hud_range'), {'text':' м'})
    pack.function('hud/tnt_line', 'scoreboard players remove #hud_fuse rv.var 1',
                  'scoreboard players operation #hud_fuse rv.var /= #two rv.var',
                  'scoreboard players add #hud_fuse rv.var 1',
                  'scoreboard players operation #hud_fuse_tail rv.var = #hud_fuse rv.var',
                  'scoreboard players operation #hud_fuse_tail rv.var %= #ten rv.var',
                  'scoreboard players operation #hud_fuse rv.var /= #ten rv.var',
                  f'execute if score #timer_tnt_cart rv.var matches 1 run return run {segment(f"{TNT_CART_NAME} ", "gold", *fuse_text)}',
                  segment(f'{TNT_NAME} ', 'gold', *fuse_text))
    pack.function('hud/coordinates',
                  *(f'execute store result score #hud_{axis} rv.var run data get entity @s Pos[{index}]' for index, axis in enumerate('xyz')),
                  segment('XYZ ', 'aqua', score('#hud_x'), {'text':' / '}, score('#hud_y'), {'text':' / '}, score('#hud_z')))

    pack.function('hud/totem_count', 'scoreboard players set #hud_totems rv.var 0',
                  *(command for selection in ('inventory.*','hotbar.*','weapon.offhand') for command in (
                      'scoreboard players set #hud_slot rv.var 0',
                      f'execute store result score #hud_slot rv.var if items entity @s {selection} minecraft:totem_of_undying',
                      'scoreboard players operation #hud_totems rv.var += #hud_slot rv.var',
                  )))
    pack.function('hud/totems', 'function rimvisuals:hud/totem_count', segment('Тотемы ', 'gold', score('#hud_totems')))
    pack.function('hud/saturation',
                  'execute store result score #hud_food rv.var run data get entity @s foodLevel',
                  'execute store result score #hud_sat rv.var run data get entity @s foodSaturationLevel 10',
                  'scoreboard players operation #hud_sat_fraction rv.var = #hud_sat rv.var',
                  'scoreboard players operation #hud_sat_fraction rv.var %= #ten rv.var',
                  'scoreboard players operation #hud_sat rv.var /= #ten rv.var',
                  segment('Еда ', 'gold', score('#hud_food'), {'text': '/20 · насыщ. '}, score('#hud_sat'), {'text': '.'}, score('#hud_sat_fraction')))
    pack.function('hud/low_health',
                  'execute store result score #hud_hp rv.var run data get entity @s Health 10',
                  'scoreboard players set #hud_limit rv.var 6',
                  'execute if score @s rv.low_limit matches 1..20 run scoreboard players operation #hud_limit rv.var = @s rv.low_limit',
                  'scoreboard players operation #hud_limit rv.var *= #ten rv.var',
                  'execute if score #hud_hp rv.var matches 1.. if score #hud_hp rv.var <= #hud_limit rv.var run function rimvisuals:hud/low_health_line')
    pack.function('hud/low_health_line',
                  'scoreboard players operation #hud_hp_fraction rv.var = #hud_hp rv.var',
                  'scoreboard players operation #hud_hp_fraction rv.var %= #ten rv.var',
                  'scoreboard players operation #hud_hp rv.var /= #ten rv.var',
                  segment('Мало здоровья ', 'red', score('#hud_hp'), {'text': '.'}, score('#hud_hp_fraction'), {'text': ' ♥'}))

    pack.function('hud/yaw',
                  'execute store result score #hud_yaw rv.var run data get entity @s Rotation[0] 8',
                  'scoreboard players operation #hud_yaw rv.var %= #yaw_turn rv.var',
                  'scoreboard players add #hud_yaw rv.var 180',
                  'scoreboard players operation #hud_yaw rv.var /= #yaw_octant rv.var',
                  'scoreboard players operation #hud_yaw rv.var %= #eight rv.var')
    for index, name in enumerate(('Ю', 'ЮЗ', 'З', 'СЗ', 'С', 'СВ', 'В', 'ЮВ')):
        pack.function(f'hud/direction_{index}', segment(name, 'aqua'))
    pack.function('hud/compass', 'function rimvisuals:hud/yaw',
                  *(f'execute if score #hud_yaw rv.var matches {index} run function rimvisuals:hud/direction_{index}' for index in range(8)))
