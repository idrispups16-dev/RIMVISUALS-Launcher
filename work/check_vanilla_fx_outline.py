"""Write an isolated 1.21.11 datapack GameTest for the team-based outline."""

import argparse
import gzip
from pathlib import Path
import struct

from build_vanilla_fx import Pack
from vanilla_fx_hitbox import OUTLINE_TEAM, build_outline, outline_objectives


def nbt_string(text):
    value = text.encode('utf-8')
    return struct.pack('>H', len(value)) + value


def nbt_tag(kind, name, value):
    return bytes([kind]) + nbt_string(name) + value


def nbt_compound(*parts):
    return b''.join(parts) + b'\0'


def nbt_list(kind, *parts):
    return bytes([kind]) + struct.pack('>i', len(parts)) + b''.join(parts)


def nbt_position(*position):
    return nbt_list(3, *(struct.pack('>i', axis) for axis in position))


def structure():
    def block(position, state, *data):
        parts = [nbt_tag(9, 'pos', nbt_position(*position)), nbt_tag(3, 'state', struct.pack('>i', state))]
        if data:
            parts.append(nbt_tag(10, 'nbt', nbt_compound(*data)))
        return nbt_compound(*parts)

    def palette(name, **properties):
        return nbt_compound(nbt_tag(8, 'Name', nbt_string(f'minecraft:{name}')),
                            nbt_tag(10, 'Properties', nbt_compound(*(
                                nbt_tag(8, key, nbt_string(value)) for key, value in properties.items()))))

    start = nbt_tag(8, 'id', nbt_string('minecraft:test_block'))
    marker = nbt_compound(
        nbt_tag(9, 'pos', nbt_list(6, *(struct.pack('>d', axis) for axis in (1.5, 1.0, 1.5)))),
        nbt_tag(9, 'blockPos', nbt_position(1, 1, 1)),
        nbt_tag(10, 'nbt', nbt_compound(nbt_tag(8, 'id', nbt_string('minecraft:marker')),
                                      nbt_tag(9, 'Tags', nbt_list(8, nbt_string('rv.outline_origin'))))),
    )
    return gzip.compress(nbt_tag(10, '', nbt_compound(
        nbt_tag(3, 'DataVersion', struct.pack('>i', 4671)),
        nbt_tag(9, 'size', nbt_position(6, 4, 6)),
        nbt_tag(9, 'palette', nbt_list(10, palette('stone'), palette('test_block', mode='start'),
                                      palette('test_block', mode='accept'))),
        nbt_tag(9, 'blocks', nbt_list(10, *(block((x, 0, z), 0) for x in range(6) for z in range(6)),
                                     block((0, 1, 1), 1, start), block((3, 1, 1), 2, start))),
        nbt_tag(9, 'entities', nbt_list(10, marker)),
    )))


def generate(destination):
    pack = Pack('RimOutlineTest.zip', [94, 1], 'Disposable RIMVISUALS native outline verification')
    build_outline(pack)
    pack.json('data/minecraft/tags/function/load.json', {'values': ['rimvisuals:outline_test/load']})
    pack.function('outline_test/load', 'scoreboard objectives add rv.var dummy',
                  *(f'scoreboard objectives add {name} {kind}' for name, kind in outline_objectives()),
                  'function rimvisuals:hitbox/outline_reset')
    pack.json('data/rimvisuals/test_instance/outline.json', {
        'type': 'minecraft:block_based', 'environment': 'rimvisuals:outline_test',
        'structure': 'rimvisuals:outline_test', 'max_ticks': 80,
    })
    pack.json('data/rimvisuals/test_environment/outline_test.json', {
        'type': 'minecraft:function', 'setup': 'rimvisuals:outline_test/setup',
    })
    pack.function('outline_test/setup', 'schedule function rimvisuals:outline_test/run 12t')
    origin = '@e[type=minecraft:marker,tag=rv.outline_origin,limit=1]'
    pack.function('outline_test/run',
                  f'execute unless entity {origin} run return run schedule function rimvisuals:outline_test/run 2t',
                  f'execute at {origin} run function rimvisuals:outline_test/verify')
    pack.entries['data/rimvisuals/structure/outline_test.nbt'] = structure()

    pig = '@e[type=minecraft:pig,tag=rv.outline_pig,limit=1,distance=..6]'
    external = '@e[type=minecraft:pig,tag=rv.outline_external,limit=1,distance=..6]'
    glow = 'active_effects[{id:"minecraft:glowing"}]'
    pack.function('outline_test/verify',
                  'scoreboard players set #outline_fixture_stage rv.var 1',
                  'summon minecraft:pig ~2 ~ ~1 {NoAI:1b,Tags:["rv.outline_pig"]}',
                  'summon minecraft:pig ~2 ~ ~2 {NoAI:1b,Tags:["rv.outline_external"]}',
                  'scoreboard players set #outline_players rv.var 2',
                  'scoreboard players set #rv_outline_choice rv.var 3',
                  f'execute as {pig} run function rimvisuals:hitbox/outline',
                  f'execute if data entity {pig} {glow} run return fail',
                  f'execute if entity @e[type=minecraft:pig,tag=rv.outline_pig,team={OUTLINE_TEAM},distance=..6] run return fail',
                  'scoreboard players set #outline_fixture_stage rv.var 2',
                  'scoreboard players set #outline_players rv.var 1',
                  f'execute as {pig} run function rimvisuals:hitbox/outline',
                  f'execute unless entity @e[type=minecraft:pig,tag=rv.outline_pig,team={OUTLINE_TEAM},distance=..6] run return fail',
                  f'execute unless data entity {pig} {glow} run return fail',
                  f'execute store success score #outline_color_test rv.var run team modify {OUTLINE_TEAM} color gold',
                  'execute unless score #outline_color_test rv.var matches 0 run return fail',
                  'scoreboard players set #outline_fixture_stage rv.var 3',
                  'function rimvisuals:hitbox/outline_tick',
                  'execute unless score #rv_outline_owned rv.var matches 0 run return fail',
                  f'execute unless entity @e[type=minecraft:pig,tag=rv.outline_pig,team=,distance=..6] run return fail',
                  f'execute unless data entity {pig} {glow} run return fail',
                  'scoreboard players set #outline_fixture_stage rv.var 4',
                  f'effect clear {pig} minecraft:glowing',
                  f'team add {OUTLINE_TEAM}',
                  f'team modify {OUTLINE_TEAM} color green',
                  'team add rv_outline_ext',
                  f'team join rv_outline_ext {external}',
                  f'effect give {external} minecraft:glowing 7 2 true',
                  f'execute store result score #outline_old_len rv.var run data get entity {external} {glow}.duration',
                  'scoreboard players set #outline_players rv.var 1',
                  f'execute as {external} run function rimvisuals:hitbox/outline',
                  f'execute store result score #outline_new_len rv.var run data get entity {external} {glow}.duration',
                  'execute unless score #outline_old_len rv.var = #outline_new_len rv.var run return fail',
                  'execute unless entity @e[type=minecraft:pig,tag=rv.outline_external,team=rv_outline_ext,distance=..6] run return fail',
                  'scoreboard players set #outline_fixture_stage rv.var 5',
                  f'execute as {pig} run function rimvisuals:hitbox/outline',
                  'execute unless score #rv_outline_owned rv.var matches 0 run return fail',
                  f'execute unless entity @e[type=minecraft:pig,tag=rv.outline_pig,team=,distance=..6] run return fail',
                  f'execute store success score #outline_color_test rv.var run team modify {OUTLINE_TEAM} color green',
                  'execute unless score #outline_color_test rv.var matches 0 run return fail',
                  f'execute unless data entity {pig} {glow} run return fail',
                  f'team remove {OUTLINE_TEAM}',
                  'team remove rv_outline_ext',
                  'scoreboard players set #outline_fixture_stage rv.var 6',
                  'setblock ~1 ~ ~ minecraft:redstone_block')
    destination.mkdir(parents=True, exist_ok=True)
    return pack.write(destination)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('destination', type=Path)
    print(generate(cli.parse_args().destination))
