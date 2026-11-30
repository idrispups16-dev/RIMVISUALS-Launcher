"""Actionbar readouts from the current Minecraft player's state."""

from vanilla_fx_hud import append, score, segment


STORAGE = 'rimvisuals:player_hud'
ARMOR_SLOTS = (
    ('head', 'helmet', 'head_armor', 11, (275,)),
    ('chest', 'chestplate', 'chest_armor', 16, (432,)),
    ('legs', 'leggings', 'leg_armor', 15, ()),
    ('feet', 'boots', 'foot_armor', 13, ()),
)


def player_hud_objectives():
    for field in ('x', 'z', 'time', 'dim', 'bps'):
        yield f'rv.speed_{field}', 'dummy'


def build_player_hud(pack):
    build_speed(pack)
    build_armor(pack)
    build_potions(pack)
    build_inventory(pack)


def build_speed(pack):
    pack.function('player_hud/speed',
                  'execute store result score #rv_speed_time rv.var run time query gametime',
                  'scoreboard players set #rv_speed_dim rv.var 0',
                  *(f'execute if dimension minecraft:{name} run scoreboard players set #rv_speed_dim rv.var {index}'
                    for index, name in enumerate(('overworld', 'the_nether', 'the_end'), 1)),
                  'execute unless score #rv_speed_time rv.var = @s rv.speed_time run function rimvisuals:player_hud/speed_sample',
                  'execute unless score #rv_speed_dim rv.var = @s rv.speed_dim run function rimvisuals:player_hud/speed_sample',
                  'scoreboard players operation #rv_bps_whole rv.var = @s rv.speed_bps',
                  'scoreboard players operation #rv_bps_tenths rv.var = @s rv.speed_bps',
                  'scoreboard players operation #rv_bps_whole rv.var /= #ten rv.var',
                  'scoreboard players operation #rv_bps_tenths rv.var %= #ten rv.var',
                  segment('BPS ', 'aqua', score('#rv_bps_whole'), {'text': '.'}, score('#rv_bps_tenths')))

    # A 1/64-block position fits a signed score throughout the vanilla world border.
    pack.function('player_hud/speed_sample',
                  'scoreboard players set @s rv.speed_bps 0',
                  f'data modify storage {STORAGE} pos set from entity @s Pos',
                  *(f'execute store result score #rv_speed_{axis} rv.var run data get storage {STORAGE} pos[{index}] 64'
                    for axis, index in (('x', 0), ('z', 2))),
                  'scoreboard players operation #rv_speed_dt rv.var = #rv_speed_time rv.var',
                  'scoreboard players operation #rv_speed_dt rv.var -= @s rv.speed_time',
                  'execute if score #rv_speed_dt rv.var matches 1..12 if score #rv_speed_dim rv.var = @s rv.speed_dim run function rimvisuals:player_hud/speed_delta',
                  *(f'scoreboard players operation @s rv.speed_{field} = #rv_speed_{field} rv.var'
                    for field in ('x', 'z', 'time', 'dim')))

    # Drop discontinuities above eight blocks per tick on either axis, and bound the squaring below.
    pack.function('player_hud/speed_delta',
                  'scoreboard players operation #rv_speed_dx rv.var = #rv_speed_x rv.var',
                  'scoreboard players operation #rv_speed_dz rv.var = #rv_speed_z rv.var',
                  'scoreboard players operation #rv_speed_dx rv.var -= @s rv.speed_x',
                  'scoreboard players operation #rv_speed_dz rv.var -= @s rv.speed_z',
                  'scoreboard players set #rv_speed_length rv.var 0',
                  'scoreboard players operation #rv_speed_length rv.var -= #rv_speed_dx rv.var',
                  'scoreboard players operation #rv_speed_length rv.var > #rv_speed_dx rv.var',
                  'scoreboard players set #rv_speed_tmp rv.var 0',
                  'scoreboard players operation #rv_speed_tmp rv.var -= #rv_speed_dz rv.var',
                  'scoreboard players operation #rv_speed_tmp rv.var > #rv_speed_dz rv.var',
                  'scoreboard players operation #rv_speed_dt rv.var *= #sixtyfour rv.var',
                  'scoreboard players operation #rv_speed_limit rv.var = #rv_speed_dt rv.var',
                  'scoreboard players operation #rv_speed_limit rv.var *= #eight rv.var',
                  'execute if score #rv_speed_length rv.var > #rv_speed_limit rv.var run return 0',
                  'execute if score #rv_speed_tmp rv.var > #rv_speed_limit rv.var run return 0',
                  'scoreboard players operation #rv_speed_length rv.var += #rv_speed_tmp rv.var',
                  'execute if score #rv_speed_length rv.var matches 0 run return 0',
                  'scoreboard players operation #rv_speed_dx rv.var *= #four rv.var',
                  'scoreboard players operation #rv_speed_dz rv.var *= #four rv.var',
                  'scoreboard players operation #rv_speed_length rv.var *= #four rv.var',
                  'scoreboard players operation #rv_speed_dt rv.var *= #four rv.var',
                  'scoreboard players operation #rv_speed_dx rv.var *= #rv_speed_dx rv.var',
                  'scoreboard players operation #rv_speed_dz rv.var *= #rv_speed_dz rv.var',
                  'scoreboard players operation #rv_speed_dx rv.var += #rv_speed_dz rv.var',
                  'function rimvisuals:player_hud/speed_sqrt',
                  'scoreboard players operation #rv_speed_length rv.var *= #twenty rv.var',
                  'scoreboard players operation #rv_speed_length rv.var *= #ten rv.var',
                  'scoreboard players operation #rv_speed_tmp rv.var = #rv_speed_dt rv.var',
                  'scoreboard players operation #rv_speed_tmp rv.var /= #two rv.var',
                  'scoreboard players operation #rv_speed_length rv.var += #rv_speed_tmp rv.var',
                  'scoreboard players operation #rv_speed_length rv.var /= #rv_speed_dt rv.var',
                  'scoreboard players operation @s rv.speed_bps = #rv_speed_length rv.var')

    # Newton iteration starts at abs(dx) + abs(dz), with four subunits of precision per position unit.
    pack.function('player_hud/speed_sqrt',
                  'scoreboard players operation #rv_speed_tmp rv.var = #rv_speed_dx rv.var',
                  'scoreboard players operation #rv_speed_tmp rv.var /= #rv_speed_length rv.var',
                  'scoreboard players operation #rv_speed_tmp rv.var += #rv_speed_length rv.var',
                  'scoreboard players operation #rv_speed_tmp rv.var /= #two rv.var',
                  'execute if score #rv_speed_tmp rv.var >= #rv_speed_length rv.var run return 0',
                  'scoreboard players operation #rv_speed_length rv.var = #rv_speed_tmp rv.var',
                  'function rimvisuals:player_hud/speed_sqrt')


def icon(atlas, sprite):
    return {'object': 'atlas', 'atlas': f'minecraft:{atlas}', 'sprite': f'minecraft:{sprite}'}


def build_armor(pack):
    empty = ' '.join(f'unless data storage {STORAGE} armor.{slot}' for slot, *_ in ARMOR_SLOTS)
    pack.function('player_hud/armor',
                  'scoreboard players set #rv_armor_render rv.var 1',
                  'function rimvisuals:player_hud/armor/read')
    pack.function('player_hud/armor/read',
                  'scoreboard players set #rv_armor_min rv.var 101',
                  f'data modify storage {STORAGE} armor set value {{}}',
                  f'data modify storage {STORAGE} armor set from entity @s equipment',
                  f'execute {empty} run return 0',
                  'scoreboard players set #rv_armor_hundred rv.var 100',
                  f'execute if score #rv_armor_render rv.var matches 1 run {segment("Броня", "yellow")}',
                  *(f'execute if data storage {STORAGE} armor.{slot} run function rimvisuals:player_hud/armor/{slot}'
                    for slot, *_ in ARMOR_SLOTS))

    # Equipment in NBT contains only overridden components. Item predicates see prototype defaults too.
    for slot, texture, tag, durability_base, other_durabilities in ARMOR_SLOTS:
        path = f'player_hud/armor/{slot}'
        item = f'armor.{slot}'
        nbt_item = f'{STORAGE} {item}'
        max_component = f'{nbt_item}.components."minecraft:max_damage"'
        damage_component = f'{nbt_item}.components."minecraft:damage"'
        default_durabilities = [durability_base * material for material in (5, 7, 11, 15, 33, 37)]
        default_durabilities.extend(other_durabilities)
        percent = f'#rv_armor_{slot}'
        icon_checks = [f'#minecraft:{tag}']
        if slot == 'chest':
            icon_checks.append('minecraft:elytra')
        pack.function(path,
                      f'data modify storage {STORAGE} armor_icon set value {{atlas:"gui",sprite:"container/slot/{texture}"}}',
                      *(f'execute if items entity @s {item} {check} run function rimvisuals:{path}_icon' for check in icon_checks),
                      f'execute if items entity @s {item} *[minecraft:unbreakable] if score #rv_armor_render rv.var matches 1 run return run function rimvisuals:player_hud/armor/unbreakable with storage {STORAGE} armor_icon',
                      f'execute if items entity @s {item} *[minecraft:unbreakable] run return 0',
                      'scoreboard players set #rv_armor_max rv.var 0',
                      f'execute if data storage {max_component} store result score #rv_armor_max rv.var run data get storage {max_component}',
                      *(f'execute if score #rv_armor_max rv.var matches 0 if items entity @s {item} *[minecraft:max_damage={maximum}] run scoreboard players set #rv_armor_max rv.var {maximum}'
                        for maximum in default_durabilities),
                      f'execute unless items entity @s {item} *[minecraft:damage] if score #rv_armor_render rv.var matches 1 run return run function rimvisuals:player_hud/armor/item_only with storage {STORAGE} armor_icon',
                      f'execute unless items entity @s {item} *[minecraft:damage] run return 0',
                      f'execute if score #rv_armor_max rv.var matches 0 if score #rv_armor_render rv.var matches 1 run return run function rimvisuals:player_hud/armor/item_only with storage {STORAGE} armor_icon',
                      'execute if score #rv_armor_max rv.var matches 0 run return 0',
                      'scoreboard players set #rv_armor_damage rv.var 0',
                      f'execute if data storage {damage_component} store result score #rv_armor_damage rv.var run data get storage {damage_component}',
                      'function rimvisuals:player_hud/armor/percent',
                      f'scoreboard players operation {percent} rv.var = #rv_armor_left rv.var',
                      'scoreboard players operation #rv_armor_min rv.var < #rv_armor_left rv.var',
                      f'execute if score #rv_armor_render rv.var matches 1 run function rimvisuals:{path}_value with storage {STORAGE} armor_icon')
        pack.function(f'{path}_icon',
                      f'data modify storage {STORAGE} armor_icon.atlas set value "items"',
                      f'data modify storage {STORAGE} armor_icon.sprite set string storage {nbt_item}.id 10',
                      f'function rimvisuals:player_hud/armor/item_sprite with storage {STORAGE} armor_icon')
        pack.function(f'{path}_value',
                      '$' + append(icon('$(atlas)', '$(sprite)'), score(percent), {'text': '%'}))

    pack.function('player_hud/armor/item_sprite',
                  f'$data modify storage {STORAGE} armor_icon.sprite set value "item/$(sprite)"')
    pack.function('player_hud/armor/item_only', '$' + append(icon('$(atlas)', '$(sprite)')))
    pack.function('player_hud/armor/unbreakable', '$' + append(icon('$(atlas)', '$(sprite)'), {'text': '∞'}))
    pack.function('player_hud/armor/percent',
                  'scoreboard players operation #rv_armor_left rv.var = #rv_armor_max rv.var',
                  'scoreboard players operation #rv_armor_left rv.var -= #rv_armor_damage rv.var',
                  'execute if score #rv_armor_left rv.var matches ..0 run return run scoreboard players set #rv_armor_left rv.var 0',
                  'execute if score #rv_armor_max rv.var matches ..21474836 run scoreboard players operation #rv_armor_left rv.var *= #rv_armor_hundred rv.var',
                  'execute if score #rv_armor_max rv.var matches 21474837.. run scoreboard players operation #rv_armor_max rv.var /= #rv_armor_hundred rv.var',
                  'scoreboard players operation #rv_armor_left rv.var /= #rv_armor_max rv.var',
                  'scoreboard players operation #rv_armor_left rv.var < #rv_armor_hundred rv.var')


def build_potions(pack):
    # Keep the actionbar compact by showing two timers and counting any additional effects.
    pack.function('player_hud/potion',
                  f'data modify storage {STORAGE} effects set value []',
                  f'data modify storage {STORAGE} effects set from entity @s active_effects',
                  f'execute unless data storage {STORAGE} effects[0] run return 0',
                  'scoreboard players set #rv_effect_minute rv.var 60',
                  'function rimvisuals:player_hud/potion/effect_0',
                  f'execute if data storage {STORAGE} effects[1] run function rimvisuals:player_hud/potion/effect_1',
                  f'execute if data storage {STORAGE} effects[2] run function rimvisuals:player_hud/potion/more')
    for index in range(2):
        path = f'player_hud/potion/effect_{index}'
        effect = f'{STORAGE} effects[{index}]'
        level = f'#rv_effect_level_{index}'
        minutes = f'#rv_effect_minutes_{index}'
        tens = f'#rv_effect_tens_{index}'
        ones = f'#rv_effect_ones_{index}'
        parts = (icon('gui', 'mob_effect/$(name)'), {'text': ' '}, score(level), {'text': ' · '})
        if index == 0:
            parts = ({'text': 'Эфф. ', 'color': 'light_purple'}, *parts)
        pack.function(path,
                      f'data modify storage {STORAGE} effect_icon.name set string storage {effect}.id 10',
                      f'scoreboard players set {level} rv.var 0',
                      f'execute if data storage {effect}.amplifier store result score {level} rv.var run data get storage {effect}.amplifier',
                      f'scoreboard players add {level} rv.var 1',
                      f'scoreboard players set {ones} rv.var 0',
                      f'execute if data storage {effect}.duration store result score {ones} rv.var run data get storage {effect}.duration',
                      f'execute if score {ones} rv.var matches -1 run return run function rimvisuals:{path}_infinite with storage {STORAGE} effect_icon',
                      f'scoreboard players remove {ones} rv.var 1',
                      f'scoreboard players operation {ones} rv.var /= #twenty rv.var',
                      f'scoreboard players add {ones} rv.var 1',
                      f'scoreboard players operation {minutes} rv.var = {ones} rv.var',
                      f'scoreboard players operation {minutes} rv.var /= #rv_effect_minute rv.var',
                      f'scoreboard players operation {ones} rv.var %= #rv_effect_minute rv.var',
                      f'scoreboard players operation {tens} rv.var = {ones} rv.var',
                      f'scoreboard players operation {tens} rv.var /= #ten rv.var',
                      f'scoreboard players operation {ones} rv.var %= #ten rv.var',
                      f'function rimvisuals:{path}_time with storage {STORAGE} effect_icon')
        pack.function(f'{path}_time', '$' + append(*parts, score(minutes), {'text': ':'}, score(tens), score(ones)))
        pack.function(f'{path}_infinite', '$' + append(*parts, {'text': '∞'}))

    pack.function('player_hud/potion/more',
                  f'execute store result score #rv_effect_more rv.var run data get storage {STORAGE} effects',
                  'scoreboard players remove #rv_effect_more rv.var 2',
                  append({'text': '+'}, score('#rv_effect_more')))


def build_inventory(pack):
    pack.function('player_hud/inventory',
                  f'data modify storage {STORAGE} inventory set value []',
                  f'data modify storage {STORAGE} inventory set from entity @s Inventory',
                  f'execute store result score #rv_inv_hotbar rv.var run data get storage {STORAGE} inventory',
                  *(f'data remove storage {STORAGE} inventory[{{Slot:{slot}b}}]' for slot in range(9)),
                  f'execute store result score #rv_inv_main rv.var run data get storage {STORAGE} inventory',
                  'scoreboard players operation #rv_inv_hotbar rv.var -= #rv_inv_main rv.var',
                  segment('Инв. ', 'green', score('#rv_inv_main'), {'text': '/27 · Панель '},
                          score('#rv_inv_hotbar'), {'text': '/9'}))
