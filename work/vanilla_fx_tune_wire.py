"""Share native visual presets between vanilla dialogs and ClickGUI."""

import json
from math import prod

from vanilla_fx_events import event_line
from vanilla_fx_tuning import PRESETS, TUNING_NAMES


TUNE_START = 43000
TUNE_LIMIT = 49152


def tuning_specs():
    start = TUNE_START
    for key, (default, fields) in PRESETS.items():
        size = prod(len(options) for _, _, options in fields)
        if start + size > TUNE_LIMIT:
            raise ValueError('Visual settings exceed the bridge payload range')
        yield {'key': key, 'name': TUNING_NAMES[key], 'start': start, 'size': size,
               'defaultCode': default, 'fields': fields}
        start += size


def write_tuning_schema(path):
    data = json.dumps(list(tuning_specs()), ensure_ascii=False, separators=(',', ':'))
    path.write_text('/* Generated from the vanilla visual presets. */\n'
                    f'(() => {{ const specs = {data};\n'
                    'if (typeof module === "object" && module.exports) module.exports = specs;\n'
                    'else window.rimWorldTuningSchema = specs; })();\n', encoding='utf-8')


def build_tune_wire(pack):
    specs = list(tuning_specs())
    pack.function('tune_wire/write',
                  'execute unless score @s rv.fx_leave = @s rv.fx_join run return 0',
                  *(f'execute if score #payload rv.var matches {spec["start"]}..{spec["start"] + spec["size"] - 1} '
                    f'run return run function rimvisuals:tune_wire/{spec["key"]}' for spec in specs))
    scores = []
    snapshot = []
    for index, spec in enumerate(specs):
        key, start, fields = spec['key'], spec['start'], spec['fields']
        score = f'#rv_tune_wire_{index}'
        scores.append(score)
        snapshot.extend((f'scoreboard players set {score} rv.var {spec["defaultCode"]}',
                         f'execute if score @s rv.t_{key} matches {10 ** len(fields)}.. run scoreboard players operation {score} rv.var = @s rv.t_{key}'))
        unpack = []
        for _, _, options in reversed(fields):
            unpack.extend((f'scoreboard players set #rv_tune_radix rv.var {len(options)}',
                           'scoreboard players operation #rv_tune_digit rv.var = #rv_tune_index rv.var',
                           'scoreboard players operation #rv_tune_digit rv.var %= #rv_tune_radix rv.var',
                           'scoreboard players add #rv_tune_digit rv.var 1',
                           'scoreboard players operation #rv_tune_digit rv.var *= #rv_tune_place rv.var',
                           'scoreboard players operation #rv_tune_value rv.var += #rv_tune_digit rv.var',
                           'scoreboard players operation #rv_tune_index rv.var /= #rv_tune_radix rv.var',
                           'scoreboard players operation #rv_tune_place rv.var *= #ten rv.var'))
        pack.function(f'tune_wire/{key}',
                      'scoreboard players operation #rv_tune_index rv.var = #payload rv.var',
                      f'scoreboard players remove #rv_tune_index rv.var {start}',
                      f'scoreboard players set #rv_tune_value rv.var {10 ** len(fields)}',
                      'scoreboard players set #rv_tune_place rv.var 1', *unpack,
                      f'scoreboard players operation @s rv.t_{key} = #rv_tune_value rv.var',
                      'scoreboard players operation #config rv.var = #payload rv.var',
                      'function rimvisuals:bridge/reply')
    pack.function('tune_wire/send',
                  'execute unless entity @s[tag=rv.fx_link] run return 0',
                  'execute unless score @s rv.fx_leave = @s rv.fx_join run return 0',
                  *snapshot, event_line('TUNE', *scores))
