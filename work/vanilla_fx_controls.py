"""In-game controls backed by per-player vanilla scoreboards and tags."""

from functools import partial

from vanilla_fx_tuning import PRESETS
from vanilla_fx_tune_wire import TUNE_START, TUNE_LIMIT
from vanilla_fx_markers import MARKER_SLOTS
from vanilla_fx_hud import EXTRA_HUD
from vanilla_fx_swing import bind_swing_menu

EFFECTS = (
    ('jump', 'JumpCircles'), ('blood', 'BloodHit'), ('hit', 'Hit Effect'),
    ('mace', 'MaceSmash'), ('kill', 'Kill Effect'), ('trails', 'Trails'),
)
CONFIG_SLOTS = (1, 2, 3)
CONFIG_EXTRA_TAGS = (
    'no_totem', 'no_apple', 'no_tnt', 'block_on', 'health_on', 'target_on', 'item_on',
    'crit_on', 'sharpness_on', 'damage_on', 'no_pearl', 'no_projectile',
    'totem_hud_on', 'sat_hud_on', 'low_hp_on', 'compass_on',
)
CONFIG_STYLE_TAGS = ('no_tf', 'no_ts', 'tnt_hud_on', 'xyz_hud_on', 'last_focus_on')
CONFIG_WINTER_TAGS = ('steps_on', 'snow_on', 'aurora_on')
EXTRA_COMBAT = (('hit_marker', 'Hit Marker'), ('damage_tint', 'Damage Tint'),
                ('sword_trails', 'Sword Trails'), ('explosion_effects', 'Explosion Effects'),
                ('crystal_scale', 'Crystal Scale'), ('crystal_fade', 'Crystal Fade'), ('anchor_fade', 'Anchor Fade'))
CONFIG_MODULE_TAGS = tuple(f'{key}_on' for key, *_ in (*EXTRA_HUD, *EXTRA_COMBAT))
WINTER_BASE = 40960
MODULE_COMMAND_BASE = 41000
MODULE_STATE_BASE = 49152
WORLD_MODULE_TAGS = (
    'no_totem', 'no_apple', 'no_tnt', 'block_on', 'health_on', 'target_on', 'item_on', 'crit_on',
    'sharpness_on', 'damage_on', 'no_pearl', 'no_projectile', 'totem_hud_on', 'sat_hud_on',
    'low_hp_on', 'compass_on', 'no_tf', 'no_ts', 'tnt_hud_on', 'xyz_hud_on', 'last_focus_on',
    'hitbox_on', 'outline_on', 'fig_shahed', 'fig_ovulation', 'fig_prison',
)
FIGURE_TAGS = ('fig_shahed', 'fig_ovulation', 'fig_prison')
FIGURE_LABELS = ('Шахед', 'Овуляция', 'Заточение')
WORLD_MODULE_COMMAND_BASE = 41100
WORLD_MODULE_STATE_BASE = 65536
WORLD_MODULE_MAX_MASK = (1 << len(WORLD_MODULE_TAGS)) - 1
MODELS = (
    ('rabbit', 'Кролик'), ('sahur', 'Тунг Тунг Сахур'),
    ('miku', 'Мику'), ('anime', 'Аниме-тян'),
)


def button(label, tooltip, command):
    return {'label': label, 'tooltip': tooltip, 'width': 153,
            'action': {'type': 'minecraft:run_command', 'command': command}}


def open_dialog(label, target, *, tooltip=None, width=153):
    action = {'label': label, 'width': width,
              'action': {'type': 'minecraft:show_dialog', 'dialog': f'rimvisuals:{target}'}}
    if tooltip is not None:
        action['tooltip'] = tooltip
    return action


def dialog_note(text):
    return [{'type': 'minecraft:plain_message', 'contents': text, 'width': 290}]


def dialog(name, actions, columns=2, *, back=None, note=None, keep_open=False):
    page = {'type': 'minecraft:multi_action', 'title': name, 'external_title': name,
            'pause': False, 'after_action': 'none' if keep_open else 'close',
            'columns': columns, 'actions': actions,
            'exit_action': open_dialog('Назад', back, width=100) if back else {'label': 'Закрыть', 'width': 100}}
    if note:
        page['body'] = dialog_note(note)
    return page


def encode_flags(tags, bucket):
    for tag in reversed(tags):
        yield f'scoreboard players operation #{bucket} rv.var *= #two rv.var'
        yield f'execute if entity @s[tag=rv.{tag}] run scoreboard players add #{bucket} rv.var 1'


def decode_flags(tags, bucket):
    for tag in tags:
        yield f'scoreboard players operation #part rv.var = #{bucket} rv.var'
        yield 'scoreboard players operation #part rv.var %= #two rv.var'
        yield f'execute if score #part rv.var matches 0 run tag @s remove rv.{tag}'
        yield f'execute if score #part rv.var matches 1 run tag @s add rv.{tag}'
        yield f'scoreboard players operation #{bucket} rv.var /= #two rv.var'


def build_controls(pack):
    pack.json('data/minecraft/tags/dialog/quick_actions.json', {'values': ['rimvisuals:menu']})
    pack.json('data/minecraft/tags/dialog/pause_screen_additions.json', {'values': ['rimvisuals:menu']})
    pack.json('data/rimvisuals/dialog/menu.json', {
        'type': 'minecraft:dialog_list', 'title': 'RIMVISUALS', 'external_title': 'RIMVISUALS',
        'pause': False, 'columns': 2, 'button_width': 153,
        'body': dialog_note('Настройки текущего мира'),
        'dialogs': [f'rimvisuals:{page}' for page in ('visuals', 'kill_effect', 'models', 'hud', 'utilities', 'configs')],
        'exit_action': {'label': 'В игру', 'width': 100},
    })
    pack.json('data/rimvisuals/dialog/visuals.json', {
        'type': 'minecraft:dialog_list', 'title': 'Визуалы', 'external_title': 'Визуалы',
        'pause': False, 'columns': 2, 'button_width': 153,
        'dialogs': [f'rimvisuals:{page}' for page in ('effects', 'tuning', 'styles', 'ambience', 'swing')],
        'exit_action': open_dialog('Назад', 'menu', width=100),
    })

    controls = []
    bind_swing_menu(pack, controls, button, partial(dialog, back='visuals'))
    buttons = []
    kill_actions = []
    for index, (key, label) in enumerate(EFFECTS, 1):
        code = index * 10
        for offset, enabled in enumerate((True, False)):
            value = code + offset
            verb = 'Включить' if enabled else 'Выключить'
            tag_action = 'remove' if enabled else 'add'
            name = f'controls/{key}_{"on" if enabled else "off"}'
            controls.append(f'execute if score @s rv.control matches {value} run function rimvisuals:{name}')
            buttons.append(button(f'{label} · {verb.lower()}', f'{verb} {label} для своих событий', f'/trigger rv.control set {value}'))
            if key == 'kill':
                kill_actions.append(button(verb, f'{verb} эффект при своих убийствах', f'/trigger rv.control set {value}'))
            pack.function(name, f'tag @s {tag_action} rv.no_{key}',
                          f'tellraw @s {{"text":"{label} · {"включён" if enabled else "выключен"}","color":"gray"}}')
    for code, key, label in ((71, 'totem', 'Totem Fade / Scale'), (73, 'apple', 'AppleIndicator'), (75, 'tnt', 'TNT Indicator'),
                             (91, 'pearl', 'Pearl Trails'), (93, 'projectile', 'Projectile Trails'),
                             (95, 'tf', 'Totem Fade'), (97, 'ts', 'Totem Scale')):
        for offset, enabled in enumerate((True, False)):
            value = code + offset
            verb = 'Включить' if enabled else 'Выключить'
            tag_action = 'remove' if enabled else 'add'
            controls.append(f'execute if score @s rv.control matches {value} run tag @s {tag_action} rv.no_{key}')
            buttons.append(button(f'{label} · {verb.lower()}', f'{verb} {label} для своих событий', f'/trigger rv.control set {value}'))
    for code, key, label in ((77, 'block', 'Block Overlay'), (79, 'health', 'HealthIndicator'),
                             (81, 'target', 'Target ESP'), (83, 'item', 'Item Highlighter'), (85, 'crit', 'Critical Particles'),
                             (87, 'sharpness', 'Sharpness Particles'), (89, 'damage', 'Damage Particles'),
                             (121, 'last_focus', 'Target Highlight · последний удар'),
                             (155, 'hitbox', 'Visual Hitbox'),
                             (157, 'outline', 'Entity Outline · одиночный мир'),
                             *((141 + index * 2, key, label) for index, (key, label) in enumerate(EXTRA_COMBAT))):
        for offset, enabled in enumerate((True, False)):
            value = code + offset
            verb = 'Включить' if enabled else 'Выключить'
            tag_action = 'add' if enabled else 'remove'
            controls.append(f'execute if score @s rv.control matches {value} run tag @s {tag_action} rv.{key}_on')
            buttons.append(button(f'{label} · {verb.lower()}', f'{verb} {label}', f'/trigger rv.control set {value}'))
    pack.json('data/rimvisuals/dialog/effects.json', dialog('Эффекты', buttons, back='visuals'))

    ambience = []
    for code, key, label, tooltip in (
        (123, 'steps', 'Отпечатки шагов', 'Следы на снегу и мягких блоках'),
        (125, 'snow', 'Снегопад', 'Снежинки вокруг игрока под открытым небом'),
        (127, 'aurora', 'Северное сияние', 'Движущиеся цветные полосы над горизонтом'),
    ):
        for offset, (action, verb) in enumerate((('add','включить'), ('remove','выключить'))):
            value = code + offset
            controls.append(f'execute if score @s rv.control matches {value} run tag @s {action} rv.{key}_on')
            ambience.append(button(f'{label} · {verb}', tooltip, f'/trigger rv.control set {value}'))
    for code, action, label in ((129,'add','Включить зиму'), (130,'remove','Выключить зиму')):
        controls.append(f'execute if score @s rv.control matches {code} run function rimvisuals:controls/winter_{action}')
        ambience.append(button(label, 'Переключить снегопад и сияние вместе', f'/trigger rv.control set {code}'))
        pack.function(f'controls/winter_{action}', f'tag @s {action} rv.snow_on', f'tag @s {action} rv.aurora_on')
    pack.json('data/rimvisuals/dialog/ambience.json', dialog('Атмосфера', ambience, back='visuals'))

    model_buttons = []
    for index, (_, label) in enumerate(MODELS, 1):
        controls.append(f'execute if score @s rv.control matches {100 + index} run function rimvisuals:controls/model_{index}')
        model_buttons.append(button(label, 'Вид от третьего лица по F5', f'/trigger rv.control set {100 + index}'))
        pack.function(f'controls/model_{index}', f'scoreboard players set @s rv.model {index}',
                      'tag @s add rv.rabbit_on', f'tellraw @s {{"text":"Модель · {label}","color":"gray"}}')
    controls.append('execute if score @s rv.control matches 100 run function rimvisuals:rabbit/off')
    model_buttons.append(button('Вернуть мой скин', 'Выключить замену модели', '/trigger rv.control set 100'))
    for index, (operation, label) in enumerate((('add', 'Надеть China Hat'), ('remove', 'Снять China Hat')), 110):
        controls.append(f'execute if score @s rv.control matches {index} run tag @s {operation} rv.hat_on')
        model_buttons.append(button(label, 'Головной убор для вида от третьего лица', f'/trigger rv.control set {index}'))
    pack.json('data/rimvisuals/dialog/models.json', dialog('Модели', model_buttons, back='menu',
              note='Нажмите F5, чтобы увидеть модель и головной убор от третьего лица.'))

    styles = []
    for index, (key, label) in enumerate((('mint', 'Мятный'), ('ember', 'Огненный'), ('lilac', 'Сиреневый')), 1):
        value = 200 + index
        controls.append(f'execute if score @s rv.control matches {value} run scoreboard players set @s rv.palette {index}')
        styles.append(button(f'JumpCircles · {label}', 'Цвет следующего прыжка', f'/trigger rv.control set {value}'))
    for index, label in enumerate(('Жнец', 'Фантом', 'Хранитель затмения'), 1):
        value = 210 + index
        controls.append(f'execute if score @s rv.control matches {value} run scoreboard players set @s rv.death {index}')
        controls.append(f'execute if score @s rv.control matches {value} run function rimvisuals:controls/fig_clear')
        styles.append(button(f'Kill Effect · {label}', 'Фигура при следующем убийстве', f'/trigger rv.control set {value}'))
        kill_actions.append(button(label, 'Выбрать фигуру при убийстве и в предпросмотре', f'/trigger rv.control set {value}'))
    pack.function('controls/fig_clear', *(f'tag @s remove rv.{tag}' for tag in FIGURE_TAGS))
    for index, (tag, label) in enumerate(zip(FIGURE_TAGS, FIGURE_LABELS), 4):
        value = 210 + index
        pack.function(f'controls/{tag}', 'function rimvisuals:controls/fig_clear', f'tag @s add rv.{tag}',
                      f'tellraw @s {{"text":"Kill Effect · {label}","color":"gray"}}')
        controls.append(f'execute if score @s rv.control matches {value} run function rimvisuals:controls/{tag}')
        styles.append(button(f'Kill Effect · {label}', 'Фигура при следующем убийстве', f'/trigger rv.control set {value}'))
        kill_actions.append(button(label, 'Выбрать фигуру при убийстве и в предпросмотре', f'/trigger rv.control set {value}'))
    preview = button('Предпросмотр в мире', 'Закрыть меню и показать выбранную фигуру перед собой', '/trigger rv.control set 220')
    styles.append({**preview, 'label': 'Показать Kill Effect'})
    controls.append('execute if score @s rv.control matches 220 run function rimvisuals:controls/kill_preview')
    pack.function('controls/kill_preview', 'dialog clear @s', 'function rimvisuals:reaper/start')
    kill_actions.extend((preview, open_dialog('Настройки анимации', 'tune_kill',
                                            tooltip='Цвет, количество, размер и разлёт частиц вспышки')))
    pack.json('data/rimvisuals/dialog/kill_effect.json', dialog('Kill Effect', kill_actions, back='menu', keep_open=True))
    for index, label in enumerate(('малый','обычный','крупный'), 1):
        value = 230 + index
        controls.append(f'execute if score @s rv.control matches {value} run scoreboard players set @s rv.tot_size {index}')
        styles.append(button(f'Totem Scale · {label}', 'Размер показанного в мире тотема', f'/trigger rv.control set {value}'))
    pack.json('data/rimvisuals/dialog/styles.json', dialog('Режимы', styles, back='visuals'))

    slots = []
    for slot in CONFIG_SLOTS:
        for base, action, label in ((300, 'save', 'Сохранить'), (310, 'load', 'Загрузить')):
            value = base + slot
            controls.append(f'execute if score @s rv.control matches {value} run function rimvisuals:controls/{action}_{slot}')
            slots.append(button(f'{label} · слот {slot}', f'{label} параметры в слоте {slot}', f'/trigger rv.control set {value}'))
        pack.function(f'controls/save_{slot}', 'function rimvisuals:controls/encode',
                      f'scoreboard players operation @s rv.cfg{slot} = #config rv.var',
                      'function rimvisuals:controls/encode_extra',
                      f'scoreboard players operation @s rv.cfgx{slot} = #extras rv.var',
                      'function rimvisuals:controls/encode_style',
                      f'scoreboard players operation @s rv.cfgv{slot} = #styles rv.var',
                      'function rimvisuals:controls/encode_winter',
                      f'scoreboard players operation @s rv.cfgw{slot} = #winter_flags rv.var',
                      'function rimvisuals:controls/encode_modules',
                      f'scoreboard players operation @s rv.cfgm{slot} = #module_flags rv.var',
                      'function rimvisuals:controls/encode_world_modules',
                      f'scoreboard players operation @s rv.cfg_e{slot} = #world_modules rv.var',
                      *(command for key, (default, _) in PRESETS.items() for command in (
                          f'scoreboard players set @s rv.{key}c{slot} {default}',
                          f'execute if score @s rv.t_{key} matches 1.. run scoreboard players operation @s rv.{key}c{slot} = @s rv.t_{key}',
                      )),
                      f'tellraw @s {{"text":"RIMVISUALS · Слот {slot} сохранён.","color":"gray"}}')
        pack.function(f'controls/load_{slot}', f'execute unless score @s rv.cfg{slot} matches 1.. run return run tellraw @s {{"text":"Слот {slot} пуст.","color":"gray"}}',
                      f'scoreboard players operation #config rv.var = @s rv.cfg{slot}',
                      'function rimvisuals:controls/decode',
                      f'execute if score @s rv.cfgx{slot} matches 0.. run function rimvisuals:controls/load_extra_{slot}',
                      f'execute if score @s rv.cfgv{slot} matches 0.. run function rimvisuals:controls/load_style_{slot}',
                      f'execute if score @s rv.cfgw{slot} matches 0..7 run function rimvisuals:controls/load_winter_{slot}',
                      f'execute if score @s rv.cfgm{slot} matches 0..{(1 << len(CONFIG_MODULE_TAGS)) - 1} run function rimvisuals:controls/load_modules_{slot}',
                      f'execute if score @s rv.cfg_e{slot} matches 0..{WORLD_MODULE_MAX_MASK} run function rimvisuals:controls/load_world_modules_{slot}',
                      *(f'execute if score @s rv.{key}c{slot} matches 1.. run scoreboard players operation @s rv.t_{key} = @s rv.{key}c{slot}' for key in PRESETS),
                      'function rimvisuals:tune_wire/send',
                      f'tellraw @s {{"text":"RIMVISUALS · Слот {slot} загружен.","color":"gray"}}')
        pack.function(f'controls/load_extra_{slot}',
                      f'scoreboard players operation #extras rv.var = @s rv.cfgx{slot}',
                      'function rimvisuals:controls/decode_extra')
        pack.function(f'controls/load_style_{slot}',
                      f'scoreboard players operation #styles rv.var = @s rv.cfgv{slot}',
                      'function rimvisuals:controls/decode_style')
        pack.function(f'controls/load_winter_{slot}',
                      f'scoreboard players operation #winter_flags rv.var = @s rv.cfgw{slot}',
                      'function rimvisuals:controls/decode_winter')
        pack.function(f'controls/load_modules_{slot}',
                      f'scoreboard players operation #module_flags rv.var = @s rv.cfgm{slot}',
                      *decode_flags(CONFIG_MODULE_TAGS, 'module_flags'))
        pack.function(f'controls/load_world_modules_{slot}',
                      f'scoreboard players operation #world_modules rv.var = @s rv.cfg_e{slot}',
                      'function rimvisuals:controls/decode_world_modules')
    pack.json('data/rimvisuals/dialog/configs.json', dialog('Конфиги мира', slots, back='menu',
              note='Три слота хранят настройки этого игрока в текущем мире.'))

    hud_actions = []
    for code, key, label in ((401,'totem_hud','Totem Bar'), (403,'sat_hud','Saturation HUD'),
                             (405,'low_hp','Low HP'), (407,'compass','Compass HUD'),
                             (414,'tnt_hud','TNT Timer'), (416,'xyz_hud','Info HUD · XYZ'),
                             *((418 + index * 2, key, label) for index, (key, label, _) in enumerate(EXTRA_HUD))):
        for offset, (operation, label_suffix) in enumerate((('add','включить'), ('remove','выключить'))):
            value = code + offset
            controls.append(f'execute if score @s rv.control matches {value} run tag @s {operation} rv.{key}_on')
            hud_actions.append(button(f'{label} · {label_suffix}', 'Индикатор в строке над хотбаром', f'/trigger rv.control set {value}'))
    for hearts, value in ((2,411),(3,412),(5,413)):
        controls.append(f'execute if score @s rv.control matches {value} run scoreboard players set @s rv.low_limit {hearts * 2}')
        hud_actions.append(button(f'Low HP · {hearts} ♥', 'Порог предупреждения о низком здоровье', f'/trigger rv.control set {value}'))
    pack.json('data/rimvisuals/dialog/hud.json', dialog('HUD', hud_actions, back='menu'))
    utility_actions = []
    for slot in MARKER_SLOTS:
        for base, operation, label in ((500, 'save', 'Сохранить метку'), (504, 'clear', 'Удалить метку')):
            value = base + slot
            controls.append(f'execute if score @s rv.control matches {value} run function rimvisuals:markers/{operation}_{slot}')
            utility_actions.append(button(f'{label} {slot}', 'Личная метка в этом сохранении', f'/trigger rv.control set {value}'))
    for value, action, label, tip in (
        (508, 'markers/list', 'Список меток', 'Координаты и измерения сохранённых меток'),
        (509, 'shulker/read', 'Предпросмотр шалкера', 'Показать содержимое шалкера в руке'),
        (510, 'shulker/read_main', 'Шалкер в основной руке', 'Показать содержимое коробки в основной руке'),
        (511, 'shulker/read_offhand', 'Шалкер во второй руке', 'Показать содержимое коробки во второй руке'),
    ):
        controls.append(f'execute if score @s rv.control matches {value} run function rimvisuals:{action}')
        utility_actions.append(button(label, tip, f'/trigger rv.control set {value}'))
    for value, label, tip in (
        (1, 'Друзья · Отправить запрос', 'Ближайшему подходящему игроку в радиусе 12 блоков'),
        (2, 'Друзья · Принять запрос', 'Подтвердить действующее приглашение'),
        (3, 'Друзья · Список и действия', 'Выбрать друга, показать ему позицию или удалить связь'),
        (5, 'Друзья · Отменить запросы', 'Отозвать ожидающие приглашения'),
    ):
        utility_actions.append(button(label, tip, f'/trigger rv.friends set {value}'))
    pack.json('data/rimvisuals/dialog/utilities.json', dialog('Утилиты', utility_actions, back='menu'))

    # The low six bits are effect toggles. Higher bits hold palette, figure,
    # selected model, model enablement and the hat, in that order.
    pack.function('controls/encode',
                  'scoreboard players set #config rv.var 1',
                  'execute if entity @s[tag=rv.rabbit_on] run scoreboard players add #config rv.var 1',
                  'execute if entity @s[tag=rv.hat_on] run scoreboard players add #config rv.var 2',
                  *(command for objective, fallback, radix in (('rv.model', 1, '#eight'), ('rv.death', 1, '#four'), ('rv.palette', 1, '#four'))
                    for command in (f'scoreboard players operation #config rv.var *= {radix} rv.var',
                                    f'scoreboard players set #part rv.var {fallback}',
                                    f'execute if score @s {objective} matches 1.. run scoreboard players operation #part rv.var = @s {objective}',
                                    'scoreboard players operation #config rv.var += #part rv.var')),
                  *(command for key, _ in reversed(EFFECTS)
                    for command in ('scoreboard players operation #config rv.var *= #two rv.var',
                                    f'execute if entity @s[tag=rv.no_{key}] run scoreboard players add #config rv.var 1')))
    pack.function('controls/decode',
                  *(command for key, _ in EFFECTS
                    for command in ('scoreboard players operation #part rv.var = #config rv.var',
                                    'scoreboard players operation #part rv.var %= #two rv.var',
                                    f'execute if score #part rv.var matches 0 run tag @s remove rv.no_{key}',
                                    f'execute if score #part rv.var matches 1 run tag @s add rv.no_{key}',
                                    'scoreboard players operation #config rv.var /= #two rv.var')),
                  *(command for objective, radix in (('rv.palette', '#four'), ('rv.death', '#four'), ('rv.model', '#eight'))
                    for command in (f'scoreboard players operation @s {objective} = #config rv.var',
                                    f'scoreboard players operation @s {objective} %= {radix} rv.var',
                                    f'scoreboard players operation #config rv.var /= {radix} rv.var')),
                  *(f'execute if score #config rv.var matches {flag} run tag @s {"add" if flag % 2 == 0 else "remove"} rv.rabbit_on' for flag in range(1, 5)),
                  'execute if score #config rv.var matches 1..2 run tag @s remove rv.hat_on',
                  'execute if score #config rv.var matches 3..4 run tag @s add rv.hat_on')
    pack.function('controls/encode_extra',
                  'scoreboard players set #extras rv.var 0',
                  'execute if score @s rv.low_limit matches 1..20 run scoreboard players operation #extras rv.var = @s rv.low_limit',
                  *encode_flags(CONFIG_EXTRA_TAGS, 'extras'))
    pack.function('controls/decode_extra',
                  *decode_flags(CONFIG_EXTRA_TAGS, 'extras'),
                  'execute if score #extras rv.var matches 1..20 run scoreboard players operation @s rv.low_limit = #extras rv.var',
                  'execute unless score #extras rv.var matches 1..20 run scoreboard players reset @s rv.low_limit')
    pack.function('controls/encode_style', 'scoreboard players set #styles rv.var 2',
                  'execute if score @s rv.tot_size matches 1..3 run scoreboard players operation #styles rv.var = @s rv.tot_size',
                  *encode_flags(CONFIG_STYLE_TAGS, 'styles'))
    pack.function('controls/decode_style', *decode_flags(CONFIG_STYLE_TAGS, 'styles'),
                  'execute if score #styles rv.var matches 1..3 run scoreboard players operation @s rv.tot_size = #styles rv.var')
    pack.function('controls/encode_winter', 'scoreboard players set #winter_flags rv.var 0',
                  *encode_flags(CONFIG_WINTER_TAGS, 'winter_flags'))
    pack.function('controls/decode_winter', *decode_flags(CONFIG_WINTER_TAGS, 'winter_flags'))
    pack.function('controls/encode_modules', 'scoreboard players set #module_flags rv.var 0',
                  *encode_flags(CONFIG_MODULE_TAGS, 'module_flags'))
    pack.function('controls/encode_world_modules', 'scoreboard players set #world_modules rv.var 0',
                  *(f'execute if entity @s[tag={"!" if tag.startswith("no_") else ""}rv.{tag}] run scoreboard players add #world_modules rv.var {1 << index}'
                    for index, tag in enumerate(WORLD_MODULE_TAGS)))
    pack.function('controls/decode_world_modules',
                  *(command for tag in WORLD_MODULE_TAGS for command in (
                      'scoreboard players operation #part rv.var = #world_modules rv.var',
                      'scoreboard players operation #part rv.var %= #two rv.var',
                      f'execute if score #part rv.var matches 0 run tag @s {"add" if tag.startswith("no_") else "remove"} rv.{tag}',
                      f'execute if score #part rv.var matches 1 run tag @s {"remove" if tag.startswith("no_") else "add"} rv.{tag}',
                      'scoreboard players operation #world_modules rv.var /= #two rv.var',
                  )))

    pack.function('controls/apply', *controls, 'scoreboard players set @s rv.control 0')

    pack.function('bridge/receive',
                  'scoreboard players operation #ticket rv.var = @s rv.bridge',
                  'scoreboard players operation #ticket rv.var /= #bridge_base rv.var',
                  'scoreboard players operation #payload rv.var = @s rv.bridge',
                  'scoreboard players operation #payload rv.var %= #bridge_base rv.var',
                  'scoreboard players set @s rv.bridge 0',
                  'execute if score #ticket rv.var matches 1.. if score #payload rv.var matches 0 run return run function rimvisuals:bridge/ack',
                  f'execute if score #ticket rv.var matches 1.. if score #payload rv.var matches {WINTER_BASE + 8}..{WINTER_BASE + 13} if entity @s[tag=rv.fx_link] run return run function rimvisuals:bridge/write_winter',
                  f'execute if score #ticket rv.var matches 1.. if score #payload rv.var matches {MODULE_COMMAND_BASE}..{MODULE_COMMAND_BASE + len(CONFIG_MODULE_TAGS) * 2 - 1} if entity @s[tag=rv.fx_link] run return run function rimvisuals:bridge/write_modules',
                  f'execute if score #ticket rv.var matches 1.. if score #payload rv.var matches {WORLD_MODULE_COMMAND_BASE}..{WORLD_MODULE_COMMAND_BASE + len(WORLD_MODULE_TAGS) * 2 - 1} if entity @s[tag=rv.fx_link] run return run function rimvisuals:bridge/write_world_modules',
                  f'execute if score #ticket rv.var matches 1.. if score #payload rv.var matches {TUNE_START}..{TUNE_LIMIT - 1} if entity @s[tag=rv.fx_link] run return run function rimvisuals:tune_wire/write',
                  'execute if score #ticket rv.var matches 1.. if score #payload rv.var matches 8192..40959 run function rimvisuals:bridge/write')
    pack.function('bridge/write_winter',
                  *(f'execute if score #payload rv.var matches {WINTER_BASE + 8 + index * 2 + offset} run tag @s {action} rv.{tag}'
                    for index, tag in enumerate(CONFIG_WINTER_TAGS) for offset, action in enumerate(('remove','add'))),
                  'function rimvisuals:controls/encode_winter',
                  'scoreboard players operation #config rv.var = #winter_flags rv.var',
                  f'scoreboard players add #config rv.var {WINTER_BASE}',
                  'function rimvisuals:bridge/reply')
    pack.function('bridge/write_modules',
                  *(f'execute if score #payload rv.var matches {MODULE_COMMAND_BASE + index * 2 + offset} run tag @s {action} rv.{tag}'
                    for index, tag in enumerate(CONFIG_MODULE_TAGS) for offset, action in enumerate(('remove','add'))),
                  'function rimvisuals:controls/encode_modules',
                  'scoreboard players operation #config rv.var = #module_flags rv.var',
                  f'scoreboard players add #config rv.var {MODULE_STATE_BASE}',
                  'function rimvisuals:bridge/reply')
    pack.function('bridge/write_world_modules',
                  'execute unless score @s rv.fx_leave = @s rv.fx_join run return 0',
                  *(f'execute if score #payload rv.var matches {WORLD_MODULE_COMMAND_BASE + index * 2 + int(enabled)} '
                    f'run tag @s {"add" if enabled != tag.startswith("no_") else "remove"} rv.{tag}'
                    for index, tag in enumerate(WORLD_MODULE_TAGS) for enabled in (False, True)),
                  # Kill Effect figures exclude each other: switching one on switches the other two off.
                  *(f'execute if score #payload rv.var matches {WORLD_MODULE_COMMAND_BASE + WORLD_MODULE_TAGS.index(tag) * 2 + 1} '
                    f'run tag @s remove rv.{other}'
                    for tag in FIGURE_TAGS for other in FIGURE_TAGS if other != tag),
                  'function rimvisuals:controls/encode_world_modules',
                  'scoreboard players operation #config rv.var = #world_modules rv.var',
                  f'scoreboard players add #config rv.var {WORLD_MODULE_STATE_BASE}',
                  'function rimvisuals:bridge/reply')
    pack.function('bridge/write',
                  'scoreboard players operation #part rv.var = #payload rv.var',
                  'scoreboard players operation #part rv.var /= #sixtyfour rv.var',
                  'scoreboard players operation #palette_check rv.var = #part rv.var',
                  'scoreboard players operation #palette_check rv.var %= #four rv.var',
                  'scoreboard players operation #part rv.var /= #four rv.var',
                  'scoreboard players operation #death_check rv.var = #part rv.var',
                  'scoreboard players operation #death_check rv.var %= #four rv.var',
                  'scoreboard players operation #part rv.var /= #four rv.var',
                  'scoreboard players operation #model_check rv.var = #part rv.var',
                  'scoreboard players operation #model_check rv.var %= #eight rv.var',
                  'scoreboard players operation #part rv.var /= #eight rv.var',
                  'execute unless score #part rv.var matches 1..4 run return 0',
                  'execute unless score #palette_check rv.var matches 1..3 run return 0',
                  'execute unless score #death_check rv.var matches 1..3 run return 0',
                  'execute unless score #model_check rv.var matches 1..4 run return 0',
                  'function rimvisuals:controls/encode',
                  'execute unless score #config rv.var = @s rv.bridge_seen run return run function rimvisuals:bridge/ack',
                  'scoreboard players operation #config rv.var = #payload rv.var',
                  'function rimvisuals:controls/decode',
                  'function rimvisuals:bridge/ack')
    pack.function('bridge/ack', 'function rimvisuals:controls/encode',
                  'scoreboard players operation @s rv.bridge_seen = #config rv.var',
                  'function rimvisuals:bridge/reply',
                  'execute if score #payload rv.var matches 0 run return run function rimvisuals:events/link',
                  'execute unless entity @s[tag=rv.fx_link] run function rimvisuals:events/link')
    pack.function('bridge/reply',
                  'tellraw @s [{"text":"RIMVISUALS BRIDGE 1 ","color":"dark_gray"},{"score":{"name":"#ticket","objective":"rv.var"}},{"text":" "},{"score":{"name":"#config","objective":"rv.var"}}]')
