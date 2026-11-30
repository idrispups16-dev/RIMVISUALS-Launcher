"""Check native menu routing and build a disposable official 1.21.11 GameTest."""

import argparse
import json
from pathlib import Path
import re

from build_vanilla_fx import data_pack
from check_vanilla_fx_outline import structure


LEGACY_TRIGGER_IDS = set('''
    10 11 20 21 30 31 40 41 50 51 60 61 71 72 73 74 75 76 77 78 79 80 81 82 83 84 85 86 87 88 89 90
    91 92 93 94 95 96 97 98 100 101 102 103 104 110 111 121 122 123 124 125 126 127 128 129 130 141 142
    143 144 145 146 147 148 149 150 151 152 153 154 155 156 157 158 201 202 203 211 212 213 220 231 232
    233 240 241 242 243 244 301 302 303 311 312 313 401 402 403 404 405 406 407 408 411 412 413 414 415
    416 417 418 419 420 421 422 423 424 425 426 427 428 429 430 431 501 502 503 505 506 507 508 509 510 511
'''.split())


def check_registry_sources(pack):
    apply = pack.entries['data/rimvisuals/function/controls/apply.mcfunction']
    assert LEGACY_TRIGGER_IDS <= set(re.findall(r'\brv\.control matches (\d+)\b', apply))
    for entry in ('quick_actions', 'pause_screen_additions'):
        assert json.loads(pack.entries[f'data/minecraft/tags/dialog/{entry}.json'])['values'] == ['rimvisuals:menu']
    pages = {path.rsplit('/', 1)[-1][:-5]: json.loads(body) for path, body in pack.entries.items()
             if path.startswith('data/rimvisuals/dialog/') and path.endswith('.json')}
    landing = ('visuals', 'kill_effect', 'models', 'hud', 'utilities', 'configs')
    assert pages['menu']['dialogs'] == [f'rimvisuals:{page}' for page in landing]
    assert all(page in pages for page in landing)
    for page in landing:
        assert pages[page]['exit_action']['action']['dialog'] == 'rimvisuals:menu'
    kill = pages['kill_effect']
    assert kill['after_action'] == 'none' and not kill['pause']
    assert {action['action']['command'].rsplit(' ', 1)[-1] for action in kill['actions']
            if action['action']['type'] == 'minecraft:run_command'} == {'50', '51', '211', '212', '213', '220'}
    assert {action['action']['dialog'] for action in kill['actions']
            if action['action']['type'] == 'minecraft:show_dialog'} == {'rimvisuals:tune_kill'}
    assert 'tune_kill' in pages
    assert 'function rimvisuals:controls/kill_preview' in apply
    preview = pack.entries['data/rimvisuals/function/controls/kill_preview.mcfunction'].splitlines()
    assert preview == ['dialog clear @s', 'function rimvisuals:reaper/start']


def generate(destination):
    pack = data_pack()
    check_registry_sources(pack)
    pack.json('data/rimvisuals/test_instance/native_menu.json', {
        'type': 'minecraft:block_based', 'environment': 'rimvisuals:native_menu_test',
        'structure': 'rimvisuals:native_menu_test', 'max_ticks': 80,
    })
    pack.entries['data/rimvisuals/structure/native_menu_test.nbt'] = structure()
    pack.json('data/rimvisuals/test_environment/native_menu_test.json', {
        'type': 'minecraft:function', 'setup': 'rimvisuals:native_menu_test/setup',
    })
    pack.function('native_menu_test/setup', 'schedule function rimvisuals:native_menu_test/run 12t')
    origin = '@e[type=minecraft:marker,tag=rv.outline_origin,limit=1]'
    pack.function('native_menu_test/run',
                  f'execute unless entity {origin} run return run schedule function rimvisuals:native_menu_test/run 2t',
                  f'execute as {origin} at @s run function rimvisuals:native_menu_test/verify')
    pack.function('native_menu_test/verify',
                  *(f'dialog show @s rimvisuals:{page}' for page in ('menu', 'visuals', 'kill_effect', 'tune_kill',
                                                                  'models', 'hud', 'utilities', 'configs')),
                  'scoreboard players set @s rv.control 51',
                  'function rimvisuals:controls/apply',
                  'execute unless entity @s[tag=rv.no_kill] run return fail',
                  'scoreboard players set @s rv.control 50',
                  'function rimvisuals:controls/apply',
                  'execute if entity @s[tag=rv.no_kill] run return fail',
                  'scoreboard players set @s rv.control 212',
                  'function rimvisuals:controls/apply',
                  'execute unless score @s rv.death matches 2 run return fail',
                  'scoreboard players set @s rv.control 220',
                  'function rimvisuals:controls/apply',
                  'execute unless entity @e[type=minecraft:item_display,tag=rv.phantom,distance=..6] run return fail',
                  'scoreboard players set @s rv.control 104',
                  'function rimvisuals:controls/apply',
                  'execute unless score @s rv.model matches 4 run return fail',
                  'scoreboard players set @s rv.control 301',
                  'function rimvisuals:controls/apply',
                  'scoreboard players set @s rv.model 1',
                  'scoreboard players set @s rv.death 3',
                  'scoreboard players set @s rv.control 311',
                  'function rimvisuals:controls/apply',
                  'execute unless score @s rv.model matches 4 run return fail',
                  'execute unless score @s rv.death matches 2 run return fail',
                  'setblock ~1 ~ ~ minecraft:redstone_block')
    destination.mkdir(parents=True, exist_ok=True)
    return pack.write(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    print(generate(parser.parse_args().destination))
