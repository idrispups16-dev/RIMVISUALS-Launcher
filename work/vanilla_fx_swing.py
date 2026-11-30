"""Reversible native swing presets for supported held items in Java 1.21.11."""


SWING_PRESETS = (
    (241, 'smooth', 'Плавный взмах', 'whack', 10),
    (242, 'slow', 'Медленный взмах', 'whack', 16),
    (243, 'stab', 'Выпад', 'stab', 8),
    (244, 'quiet', 'Без взмаха', 'none', 6),
)
SWING_TAG = '#rimvisuals:swing_items'
SWING_OWNER = 'minecraft:custom_data={rimvisuals_swing:1b}'
SWING_DEFAULT = 'minecraft:swing_animation={}'
MAIN_HAND = 'items entity @s weapon.mainhand'


def bind_swing_menu(pack, controls, button, dialog):
    pack.json('data/rimvisuals/tags/item/swing_items.json', {'values': [
        '#minecraft:swords', '#minecraft:axes', 'minecraft:mace',
    ]})
    controls.append('execute if score @s rv.control matches 240 run function rimvisuals:swing/restore')
    actions = []
    for code, key, label, motion, ticks in SWING_PRESETS:
        actions.append(button(label, 'Применить к оружию в основной руке', f'/trigger rv.control set {code}'))
        controls.append(f'execute if score @s rv.control matches {code} run function rimvisuals:swing/{key}')
        pack.json(f'data/rimvisuals/item_modifier/swing/{key}.json', {
            'function': 'minecraft:set_components',
            'components': {
                'minecraft:swing_animation': {'type': motion, 'duration': ticks},
                'minecraft:custom_data': {'rimvisuals_swing': True},
            },
        })
        change = f'item modify entity @s weapon.mainhand rimvisuals:swing/{key}'
        pack.function(f'swing/{key}',
            f'execute unless {MAIN_HAND} {SWING_TAG} run return run tellraw @s {{"text":"Возьми меч, топор или булаву в основную руку.","color":"gray"}}',
            f'execute unless {MAIN_HAND} {SWING_TAG}[{SWING_OWNER}] if {MAIN_HAND} *[minecraft:custom_data] run return run function rimvisuals:swing/incompatible',
            f'execute unless {MAIN_HAND} {SWING_TAG}[{SWING_OWNER}] unless {MAIN_HAND} {SWING_TAG}[{SWING_DEFAULT}] run return run function rimvisuals:swing/incompatible',
            change,
            f'tellraw @s {{"text":"Swing Animations · {label}","color":"gray"}}',
        )

    actions.append(button('Вернуть обычный взмах', 'Снять стиль RIMVISUALS с оружия в основной руке', '/trigger rv.control set 240'))
    pack.json('data/rimvisuals/dialog/swing.json', dialog('Взмах оружия', actions))
    pack.json('data/rimvisuals/item_modifier/swing/restore.json', {
        'function': 'minecraft:set_components',
        'components': {'minecraft:swing_animation': {}, '!minecraft:custom_data': {}},
    })
    pack.function('swing/incompatible',
        'tellraw @s {"text":"На этом предмете уже есть собственные настройки.","color":"gray"}')
    pack.function('swing/restore',
        f'execute unless {MAIN_HAND} {SWING_TAG}[{SWING_OWNER}] run return run tellraw @s {{"text":"На предмете в основной руке нет стиля RIMVISUALS.","color":"gray"}}',
        'item modify entity @s weapon.mainhand rimvisuals:swing/restore',
        'tellraw @s {"text":"Swing Animations · обычный взмах возвращён","color":"gray"}',
    )
