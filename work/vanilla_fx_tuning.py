"""Per-player visual presets and their vanilla configuration dialogs."""

from vanilla_fx_anchor_settings import ANCHOR_PRESET, ANCHOR_TUNING_NAME
from vanilla_fx_sword_settings import SWORD_PRESET, SWORD_TUNING_NAME


COLORS = (
    ('Мятный', 0x75DCC7), ('Ледяной', 0x9BC2EF), ('Розовый', 0xFF7296),
    ('Золотой', 0xF9BF63), ('Сиреневый', 0xB68EF6),
)
PRESETS = {
    'sword': SWORD_PRESET,
    'hit': (112334, (
        ('palette', 'Цвет', tuple(label for label, _ in COLORS)),
        ('count', 'Частиц', ('4', '10', '18', '28', '40')),
        ('size', 'Размер ядра', ('0.4', '0.7', '1.0', '1.4', '1.8')),
        ('spread', 'Разлёт', ('0.05', '0.10', '0.15', '0.26', '0.38')),
        ('alpha', 'Непрозрачность облака', ('20%', '40%', '60%', '80%', '100%')),
    )),
    'pearl': (11221, (
        ('palette', 'Цвет', tuple(label for label, _ in COLORS)),
        ('size', 'Размер', ('0.4', '0.65', '0.9', '1.2', '1.6')),
        ('count', 'Частиц за шаг', ('1', '2', '4', '7', '10')),
        ('audience', 'Область', ('Свой жемчуг', 'Весь жемчуг рядом')),
    )),
    'proj': (12121, (
        ('palette', 'Цвет', tuple(label for label, _ in COLORS)),
        ('size', 'Размер', ('0.4', '0.65', '0.9', '1.2', '1.6')),
        ('count', 'Частиц за шаг', ('1', '2', '4', '7', '10')),
        ('audience', 'Область', ('Свои снаряды', 'Все снаряды рядом')),
    )),
    'hat': (122, (
        ('size', 'Ширина', ('Узкая', 'Обычная', 'Широкая')),
        ('height', 'Посадка', ('Ниже', 'Обычная', 'Выше')),
    )),
    'kill': (15222, (
        ('palette', 'Цвет вспышки', tuple(label for label, _ in COLORS)),
        ('count', 'Частиц', ('8', '24', '40', '60')),
        ('size', 'Размер частиц', ('0.6', '1.2', '1.8', '2.5')),
        ('spread', 'Разлёт', ('0.12', '0.25', '0.42', '0.60')),
    )),
    'totem': (12112, (
        ('fade_at', 'Начало затухания', ('Рано', 'Обычно', 'Поздно')),
        ('fade_left', 'Конечная видимость', ('Прозрачно', '25%', '50%')),
        ('shrink', 'Уменьшать к концу', ('Да', 'Нет')),
        ('shrink_at', 'Начало уменьшения', ('Рано', 'Обычно', 'Поздно')),
    )),
    'focus': (1354, (
        ('hold', 'Держать после удара', ('0.5 с', '1.5 с', '3 с', '5 с', '10 с')),
        ('aim_color', 'Цвет под прицелом', tuple(label for label, _ in COLORS)),
        ('hit_color', 'Цвет последнего попадания', tuple(label for label, _ in COLORS)),
    )),
    'crit': (14223, (
        ('palette', 'Цвет', tuple(label for label, _ in COLORS)),
        ('count', 'Частиц', ('6', '14', '24', '40')),
        ('size', 'Размер искр', ('0.5', '1.0', '1.5', '2.0')),
        ('alpha', 'Непрозрачность облака', ('25%', '50%', '75%', '100%')),
    )),
    'block': (112, (
        ('palette', 'Цвет', tuple(label for label, _ in COLORS)),
        ('size', 'Толщина контура', ('Тонкая', 'Обычная', 'Широкая')),
    )),
    'hitbox': (1221, (
        ('palette', 'Цвет', tuple(label for label, _ in COLORS)),
        ('size', 'Толщина', ('Тонкая', 'Обычная', 'Широкая')),
        ('subjects', 'Цели', ('Игроки и мобы', 'Только игроки', 'Только мобы')),
    )),
    'steps': (122, (
        ('hold', 'Время показа', ('2 с', '3,5 с', '6 с')),
        ('surface', 'Поверхность', ('Только снег', 'Мягкие блоки и снег')),
    )),
    'winter': (1222, (
        ('density', 'Плотность снега', ('Редкая', 'Обычная', 'Густая')),
        ('palette', 'Палитра сияния', ('Ледяная', 'Сиреневая', 'Сине-зелёная')),
        ('strength', 'Размер частиц сияния', ('Малый', 'Обычный', 'Крупный')),
    )),
    'anchor': ANCHOR_PRESET,
}
TUNING_NAMES = {'sword':SWORD_TUNING_NAME, 'hit':'Hit Particles', 'pearl':'Pearl Trails', 'proj':'Projectile Trails',
                'hat':'China Hat', 'kill':'Kill Effect', 'totem':'Totem Fade / Scale', 'focus':'Target Highlight',
                'crit':'Critical Particles', 'block':'Block Overlay', 'hitbox':'Visual Hitbox',
                'steps':'Footprints', 'winter':'Зимняя атмосфера', 'anchor':ANCHOR_TUNING_NAME}


def tuning_objectives():
    for key in PRESETS:
        yield f'rv.set_{key}', 'trigger'
        yield f'rv.t_{key}', 'dummy'


def decode_fields(fields):
    for field, _, _ in reversed(fields):
        yield f'scoreboard players operation #{field} rv.var = #tuning rv.var'
        yield f'scoreboard players operation #{field} rv.var %= #ten rv.var'
        yield 'scoreboard players operation #tuning rv.var /= #ten rv.var'


def build_tuning(pack):
    commands = []
    for key, (default, fields) in PRESETS.items():
        selection = str(default)[1:]
        name = TUNING_NAMES[key]
        inputs = [{
            'type':'minecraft:single_option', 'key':field, 'label':label,
            'options':[{'id':str(index), 'display':display, 'initial':str(index) == initial}
                       for index, display in enumerate(options, 1)],
        } for (field, label, options), initial in zip(fields, selection)]
        digits = ''.join(f'$({field})' for field, _, _ in fields)
        pack.json(f'data/rimvisuals/dialog/tune_{key}.json', {
            'type':'minecraft:multi_action', 'title':name, 'external_title':name, 'pause':False,
            'after_action':'close', 'inputs':inputs, 'columns':1,
            'actions':[{'label':'Применить', 'action':{
                'type':'minecraft:dynamic/run_command', 'template':f'/trigger rv.set_{key} set 1{digits}',
            }}],
            'exit_action':{'label':'Закрыть'},
        })
        commands.extend((f'scoreboard players enable @a rv.set_{key}',
                         f'execute as @a[scores={{rv.set_{key}=1..}}] run function rimvisuals:tune/{key}_apply'))
        pack.function(f'tune/{key}_apply',
                      f'scoreboard players operation #request rv.var = @s rv.set_{key}',
                      f'scoreboard players set @s rv.set_{key} 0',
                      'scoreboard players operation #tuning rv.var = #request rv.var',
                      *decode_fields(fields),
                      'execute unless score #tuning rv.var matches 1 run return 0',
                      *(f'execute unless score #{field} rv.var matches 1..{len(options)} run return 0' for field, _, options in fields),
                      f'scoreboard players operation @s rv.t_{key} = #request rv.var',
                      'function rimvisuals:tune_wire/send',
                      f'tellraw @s {{"text":"RIMVISUALS · {name} настроен.","color":"gray"}}')
        pack.function(f'tune/{key}_prepare', f'scoreboard players set #tuning rv.var {default}',
                      f'execute if score @s rv.t_{key} matches {10**len(fields)}.. run scoreboard players operation #tuning rv.var = @s rv.t_{key}',
                      *decode_fields(fields), f'function rimvisuals:tune/{key}_material')

    pack.function('tune/tick', *commands)
    pack.json('data/rimvisuals/dialog/tuning.json', {
        'type':'minecraft:dialog_list', 'title':'Настройки визуалов', 'external_title':'Настройки визуалов',
        'pause':False, 'columns':2,
        'dialogs':[*(f'rimvisuals:tune_{key}' for key in PRESETS), 'rimvisuals:outline_color'], 'exit_action':{'label':'Закрыть'},
    })

    pack.function('tune/kill_material',
                  *(f'execute if score #palette rv.var matches {slot} run data modify storage rimvisuals:kill_fx color set value {rgb}'
                    for slot, (_, rgb) in enumerate(COLORS, 1)),
                  *(f'execute if score #{field} rv.var matches {slot} run data modify storage rimvisuals:kill_fx {field} set value {value}'
                    for field, values in (('count', (8,24,40,60)), ('size', (.6,1.2,1.8,2.5)), ('spread', (.12,.25,.42,.60)))
                    for slot, value in enumerate(values, 1)))
    pack.function('tune/totem_material',
                  'scoreboard players set #totem_motion rv.var 12112',
                  'execute if score @s rv.t_totem matches 10000.. run scoreboard players operation #totem_motion rv.var = @s rv.t_totem',
                  'scoreboard players operation #totem_final rv.var = #fade_left rv.var',
                  'scoreboard players set #totem_shrink_at rv.var 0',
                  *(f'execute if score #fade_at rv.var matches {slot} run scoreboard players set #totem_fade_at rv.var {tick}'
                    for slot, tick in enumerate((16,24,30), 1)),
                  *(f'execute if score #shrink rv.var matches 1 if score #shrink_at rv.var matches {slot} run scoreboard players set #totem_shrink_at rv.var {tick}'
                    for slot, tick in enumerate((16,24,30), 1)))
    pack.function('tune/focus_material',
                  *(f'execute if score #hold rv.var matches {slot} run scoreboard players set #focus_hold rv.var {seconds}'
                    for slot, seconds in enumerate((10,30,60,100,200), 1)),
                  *(f'execute if score #{field} rv.var matches {slot} run data modify storage rimvisuals:focus {field} set value {rgb}'
                    for field in ('aim_color', 'hit_color') for slot, (_, rgb) in enumerate(COLORS, 1)))
    color = [f'execute if score #palette rv.var matches {slot} run scoreboard players set #crit_argb rv.var {rgb}'
             for slot, (_, rgb) in enumerate(COLORS, 1)]
    color.append('execute store result storage rimvisuals:crit_fx rgb int 1 run scoreboard players get #crit_argb rv.var')
    for slot, alpha in enumerate((64,128,191,255), 1):
        signed = (alpha - 256 if alpha >= 128 else alpha) << 24
        op = 'add' if signed >= 0 else 'remove'
        color.append(f'execute if score #alpha rv.var matches {slot} run scoreboard players {op} #crit_argb rv.var {abs(signed)}'
                     if signed != -(1 << 31) else
                     'execute if score #alpha rv.var matches 2 run scoreboard players operation #crit_argb rv.var += #min_int rv.var')
    pack.function('tune/crit_material', *color,
                  'execute store result storage rimvisuals:crit_fx argb int 1 run scoreboard players get #crit_argb rv.var',
                  *(f'execute if score #{field} rv.var matches {slot} run data modify storage rimvisuals:crit_fx {field} set value {value}'
                    for field, values in (('count', (6,14,24,40)), ('size', (.5,1.,1.5,2.)))
                    for slot, value in enumerate(values, 1)))
    pack.function('tune/block_material',
                  *(f'execute if score #palette rv.var matches {slot} run data modify storage rimvisuals:block_fx rgb set value {rgb}'
                    for slot, (_, rgb) in enumerate(COLORS, 1)),
                  *(f'execute if score #size rv.var matches {slot} run data modify storage rimvisuals:block_fx scale set value {scale}'
                    for slot, scale in enumerate((.32,.55,.85), 1)))
    pack.function('tune/hitbox_material',
                  'scoreboard players operation #box_subjects rv.var = #subjects rv.var',
                  *(f'execute if score #palette rv.var matches {slot} run data modify storage rimvisuals:hitbox_fx rgb set value {rgb}'
                    for slot, (_, rgb) in enumerate(COLORS, 1)),
                  *(f'execute if score #size rv.var matches {slot} run data modify storage rimvisuals:hitbox_fx size set value {size}'
                    for slot, size in enumerate((.28,.43,.68), 1)))
    pack.function('tune/steps_material', 'scoreboard players operation #print_surface rv.var = #surface rv.var',
                  *(f'execute if score #hold rv.var matches {slot} run scoreboard players set #print_life rv.var {ticks}'
                    for slot, ticks in enumerate((40,70,120), 1)))
    shades = ((0x8ADDF3, 0x679BD8, 0x24486C), (0x9B9FEB, 0x7970B9, 0x3C3668), (0x66D4C8, 0x60A7CB, 0x295569))
    pack.function('tune/winter_material',
                  *(f'execute if score #palette rv.var matches {slot} run data modify storage rimvisuals:winter {layer} set value {rgb}'
                    for slot, colors in enumerate(shades, 1) for layer, rgb in zip(('high', 'low', 'haze'), colors)),
                  *(f'execute if score #{field} rv.var matches {slot} run data modify storage rimvisuals:winter {field} set value {value}'
                    for field, options in (('density', (8,18,32)), ('strength', (1.1,2.05,3.15)))
                    for slot, value in enumerate(options, 1)))

    for key in ('hit', 'pearl', 'proj'):
        counts = (4,10,18,28,40) if key == 'hit' else (1,2,4,7,10)
        sizes = (.4,.7,1,1.4,1.8) if key == 'hit' else (.4,.65,.9,1.2,1.6)
        colors = [f'execute if score #palette rv.var matches {slot} run data modify storage rimvisuals:tuning color set value "#{rgb:06x}"'
                  for slot, (_, rgb) in enumerate(COLORS, 1)]
        extras = []
        if key == 'hit':
            extras = [f'execute if score #spread rv.var matches {slot} run data modify storage rimvisuals:tuning spread set value {value}'
                      for slot, value in enumerate((.05,.10,.15,.26,.38), 1)]
            extras.extend(f'execute if score #palette rv.var matches {slot} run scoreboard players set #cloud_rgb rv.var {rgb}'
                          for slot, (_, rgb) in enumerate(COLORS, 1))
            for level, alpha in enumerate((51,102,153,204,255), 1):
                signed = (alpha << 24) - ((1 << 32) if alpha >= 128 else 0)
                extras.append(f'execute if score #alpha rv.var matches {level} run scoreboard players add #cloud_rgb rv.var {signed}'
                              if signed >= 0 else f'execute if score #alpha rv.var matches {level} run scoreboard players remove #cloud_rgb rv.var {-signed}')
            extras.append('execute store result storage rimvisuals:tuning argb int 1 run scoreboard players get #cloud_rgb rv.var')
        pack.function(f'tune/{key}_material', *colors,
                      *(f'execute if score #count rv.var matches {slot} run data modify storage rimvisuals:tuning count set value {value}'
                        for slot, value in enumerate(counts, 1)),
                      *(f'execute if score #size rv.var matches {slot} run data modify storage rimvisuals:tuning size set value {value}'
                        for slot, value in enumerate(sizes, 1)), *extras)
