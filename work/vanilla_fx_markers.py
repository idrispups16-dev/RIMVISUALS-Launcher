"""Persistent per-player waypoints with dimension-aware distances."""

import json

from vanilla_fx_hud import score, segment


MARKER_SLOTS = (1, 2, 3)
MARKER_AXES = 'xyz'
MARKER_DIMENSIONS = ('overworld', 'the_nether', 'the_end')


def marker_objectives():
    for slot in MARKER_SLOTS:
        for field in (*MARKER_AXES, 'd'):
            yield f'rv.mark_{field}{slot}', 'dummy'


def marker_number(axis, slot):
    return score('@s', f'rv.mark_{axis}{slot}')


def build_markers(pack):
    pack.function('markers/dimension', 'scoreboard players set #mark_dim rv.var 0',
                  *(f'execute if dimension minecraft:{name} run scoreboard players set #mark_dim rv.var {i}'
                    for i, name in enumerate(MARKER_DIMENSIONS, 1)))
    pack.function('markers/here', 'function rimvisuals:markers/dimension',
                  *(f'execute store result score #mark_{axis} rv.var run data get entity @s Pos[{index}]'
                    for index, axis in enumerate(MARKER_AXES)))
    pack.function('markers/hud', 'function rimvisuals:markers/here',
                  'execute unless score #mark_dim rv.var matches 1.. run return 0',
                  *(f'execute if score @s rv.mark_d{slot} = #mark_dim rv.var run function rimvisuals:markers/distance_{slot}'
                    for slot in MARKER_SLOTS))
    pack.function('markers/list', 'function rimvisuals:markers/dimension',
                  *(f'execute if score @s rv.mark_d{slot} matches 1.. run function rimvisuals:markers/list_{slot}'
                    for slot in MARKER_SLOTS),
                  'execute unless score @s rv.mark_d1 matches 1.. unless score @s rv.mark_d2 matches 1.. unless score @s rv.mark_d3 matches 1.. run tellraw @s {"text":"Сохранённых меток пока нет.","color":"gray"}')
    for slot in MARKER_SLOTS:
        values = [marker_number(axis, slot) for axis in MARKER_AXES]
        location = [values[0], {'text':' / '}, values[1], {'text':' / '}, values[2]]
        saved = f'{{"text":"Метка {slot} сохранена.","color":"aqua"}}'
        removed = f'{{"text":"Метка {slot} удалена.","color":"gray"}}'
        pack.function(f'markers/save_{slot}', 'function rimvisuals:markers/here',
                      'execute unless score #mark_dim rv.var matches 1.. run return run tellraw @s {"text":"В этом измерении метки недоступны.","color":"gray"}',
                      *(f'scoreboard players operation @s rv.mark_{axis}{slot} = #mark_{axis} rv.var' for axis in MARKER_AXES),
                      f'scoreboard players operation @s rv.mark_d{slot} = #mark_dim rv.var',
                      f'tellraw @s {saved}')
        pack.function(f'markers/clear_{slot}',
                      *(f'scoreboard players reset @s rv.mark_{field}{slot}' for field in (*MARKER_AXES, 'd')),
                      f'tellraw @s {removed}')
        for i, label in enumerate(('Обычный мир', 'Нижний мир', 'Край'), 1):
            line = json.dumps([{'text':f'Метка {slot} · {label} · ', 'color':'aqua'}, *location], ensure_ascii=False)
            pack.function(f'markers/list_{slot}_{i}', f'tellraw @s {line}')
        pack.function(f'markers/list_{slot}',
                      *(f'execute if score @s rv.mark_d{slot} matches {i} run function rimvisuals:markers/list_{slot}_{i}' for i in range(1, 4)))
        pack.function(f'markers/distance_{slot}', 'scoreboard players set #mark_length rv.var 0',
                      *(command for axis in MARKER_AXES for command in (
                          f'scoreboard players operation #mark_delta rv.var = @s rv.mark_{axis}{slot}',
                          f'scoreboard players operation #mark_delta rv.var -= #mark_{axis} rv.var',
                          f'execute unless score #mark_delta rv.var matches -1024..1024 run return run function rimvisuals:markers/far_{slot}',
                          'scoreboard players operation #mark_delta rv.var *= #mark_delta rv.var',
                          'scoreboard players operation #mark_length rv.var += #mark_delta rv.var',
                      )),
                      'function rimvisuals:markers/root',
                      segment(f'М{slot} ', 'aqua', score('#mark_root'), {'text':' м'}))
        pack.function(f'markers/far_{slot}', segment(f'М{slot} ', 'aqua', *location))

    pack.function('markers/root', 'scoreboard players set #mark_root rv.var 0',
                  *(command for bit in (1024,512,256,128,64,32,16,8,4,2,1) for command in (
                      'scoreboard players operation #mark_trial rv.var = #mark_root rv.var',
                      f'scoreboard players add #mark_trial rv.var {bit}',
                      'scoreboard players operation #mark_trial rv.var *= #mark_trial rv.var',
                      f'execute if score #mark_trial rv.var <= #mark_length rv.var run scoreboard players add #mark_root rv.var {bit}',
                  )))
