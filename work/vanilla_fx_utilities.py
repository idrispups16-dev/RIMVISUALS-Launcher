"""Vanilla cooldown readout and a dialog for the contents of a held shulker."""

from vanilla_fx_hud import score, segment


# 1.21.11's default use_cooldown components and the eight stock horn instruments.
TRACKED_COOLDOWNS = (('pearl', 'ender_pearl', 'Жемчуг', 20), ('chorus', 'chorus_fruit', 'Хорус', 20),
                     ('wind', 'wind_charge', 'Заряд ветра', 10), ('horn', 'goat_horn', 'Рог', 140))
SHULKER_COLORS = ('white', 'orange', 'magenta', 'light_blue', 'yellow', 'lime', 'pink', 'gray',
                  'light_gray', 'cyan', 'purple', 'blue', 'brown', 'green', 'red', 'black')
SHULKER_STORAGE = 'rimvisuals:shulker'
SHULKER_TOOLTIP_FIELDS = ('damage', 'max_damage', 'max_stack_size', 'unbreakable', 'trim',
                          'dyed_color', 'enchantment_glint_override')


def utility_objectives():
    for key, item, _, _ in TRACKED_COOLDOWNS:
        yield f'rv.use_{key}', f'minecraft.used:minecraft.{item}'
        yield f'rv.seen_{key}', 'dummy'
        yield f'rv.cool_{key}', 'dummy'
    yield 'rv.cool_deaths', 'deathCount'
    yield 'rv.cool_seen_die', 'dummy'
    yield 'rv.cool_seen_out', 'dummy'
    yield 'rv.notice_kind', 'dummy'
    yield 'rv.notice_end', 'dummy'


def build_utilities(pack):
    pack.function('utilities/tick',
                  'execute as @a[tag=rv.cooldowns_on,gamemode=!spectator] run function rimvisuals:cooldowns/sample',
                  *(f'execute as @a[tag=!rv.cooldowns_on,scores={{rv.seen_{key}=0..}}] run function rimvisuals:cooldowns/reset_{key}'
                    for key, _, _, _ in TRACKED_COOLDOWNS),
                  'execute if score #clock rv.var matches 0 as @a[tag=rv.notice_on,gamemode=!spectator] run function rimvisuals:notices/sample')
    sample = tuple(f'function rimvisuals:cooldowns/sample_{key}' for key, _, _, _ in TRACKED_COOLDOWNS)
    pack.function('cooldowns/sample',
                  'scoreboard players add @s rv.fx_leave 0',
                  'scoreboard players add @s rv.cool_deaths 0',
                  'execute unless score @s rv.cool_seen_out = @s rv.fx_leave run return run function rimvisuals:cooldowns/prime',
                  'execute unless score @s rv.cool_seen_die = @s rv.cool_deaths run return run function rimvisuals:cooldowns/prime',
                  *sample)
    pack.function('cooldowns/prime',
                  'scoreboard players operation @s rv.cool_seen_out = @s rv.fx_leave',
                  'scoreboard players operation @s rv.cool_seen_die = @s rv.cool_deaths',
                  *(f'function rimvisuals:cooldowns/reset_{key}' for key, _, _, _ in TRACKED_COOLDOWNS),
                  *sample)
    pack.function('cooldowns/hud', *(f'execute if score @s rv.cool_{key} > #melee_time rv.var run function rimvisuals:cooldowns/show_{key}'
                                      for key, _, _, _ in TRACKED_COOLDOWNS))
    for key, _, label, ticks in TRACKED_COOLDOWNS:
        pack.function(f'cooldowns/sample_{key}',
                      f'scoreboard players add @s rv.use_{key} 0',
                      f'execute unless score @s rv.seen_{key} matches 0.. run return run scoreboard players operation @s rv.seen_{key} = @s rv.use_{key}',
                      f'execute if score @s rv.use_{key} > @s rv.seen_{key} run function rimvisuals:cooldowns/start_{key}',
                      f'scoreboard players operation @s rv.seen_{key} = @s rv.use_{key}')
        pack.function(f'cooldowns/start_{key}', f'scoreboard players operation @s rv.cool_{key} = #melee_time rv.var',
                      f'scoreboard players add @s rv.cool_{key} {ticks}')
        pack.function(f'cooldowns/reset_{key}', f'scoreboard players reset @s rv.seen_{key}',
                      f'scoreboard players reset @s rv.cool_{key}')
        pack.function(f'cooldowns/show_{key}', f'scoreboard players operation #cool_left rv.var = @s rv.cool_{key}',
                      'scoreboard players operation #cool_left rv.var -= #melee_time rv.var',
                      'scoreboard players add #cool_left rv.var 1',
                      'scoreboard players operation #cool_left rv.var /= #two rv.var',
                      'scoreboard players operation #cool_whole rv.var = #cool_left rv.var',
                      'scoreboard players operation #cool_whole rv.var /= #ten rv.var',
                      'scoreboard players operation #cool_left rv.var %= #ten rv.var',
                      # The composed actionbar evaluates all score components after these functions return.
                      f'scoreboard players operation #cool_whole_{key} rv.var = #cool_whole rv.var',
                      f'scoreboard players operation #cool_left_{key} rv.var = #cool_left rv.var',
                      segment(f'{label} ', 'light_purple', score(f'#cool_whole_{key}'), {'text':'.'},
                              score(f'#cool_left_{key}'), {'text':' с'}))

    pack.function('notices/totem', 'scoreboard players set @s rv.notice_kind 1',
                  'function rimvisuals:notices/expire')
    pack.function('notices/low', 'tag @s add rv.notice_low',
                  'execute if score @s rv.notice_kind matches 1 if score @s rv.notice_end > #melee_time rv.var run return 0',
                  'scoreboard players set @s rv.notice_kind 2', 'function rimvisuals:notices/expire')
    pack.function('notices/expire', 'scoreboard players operation @s rv.notice_end = #melee_time rv.var',
                  'scoreboard players add @s rv.notice_end 80')
    pack.function('notices/sample', 'function rimvisuals:notices/health',
                  'scoreboard players set #rv_armor_render rv.var 0',
                  'function rimvisuals:player_hud/armor/read',
                  'execute if score #rv_armor_min rv.var matches 13.. run tag @s remove rv.notice_armor',
                  'execute if score #rv_armor_min rv.var matches 0..10 unless entity @s[tag=rv.notice_armor] run function rimvisuals:notices/armor')
    pack.function('notices/health', 'execute store result score #notice_health rv.var run data get entity @s Health 10',
                  'execute if score #notice_health rv.var matches 71.. run tag @s remove rv.notice_low',
                  'execute if score #notice_health rv.var matches 1..60 unless entity @s[tag=rv.notice_low] run function rimvisuals:notices/low')
    pack.function('notices/armor', 'tag @s add rv.notice_armor',
                  'execute if score @s rv.notice_kind matches 1..2 if score @s rv.notice_end > #melee_time rv.var run return 0',
                  'scoreboard players set @s rv.notice_kind 3', 'function rimvisuals:notices/expire')
    pack.function('notices/hud', 'execute unless score @s rv.notice_end > #melee_time rv.var run return 0',
                  f'execute if score @s rv.notice_kind matches 1 run {segment("Тотем сработал", "gold")}',
                  f'execute if score @s rv.notice_kind matches 2 run {segment("Низкое здоровье", "red")}',
                  f'execute if score @s rv.notice_kind matches 3 run {segment("Броня почти сломана", "gold")}')

    build_shulker_preview(pack)


def build_shulker_preview(pack):
    storage = SHULKER_STORAGE
    boxes = '#rimvisuals:shulker_boxes'
    pack.json('data/rimvisuals/tags/item/shulker_boxes.json', {'values':[
        'minecraft:shulker_box', *(f'minecraft:{color}_shulker_box' for color in SHULKER_COLORS),
    ]})
    pack.function('shulker/read',
                  f'execute if items entity @s weapon.mainhand {boxes} run return run function rimvisuals:shulker/read_main',
                  f'execute if items entity @s weapon.offhand {boxes} run return run function rimvisuals:shulker/read_offhand',
                  'tellraw @s {"text":"Возьми шалкер в любую руку.","color":"gray"}')
    for hand, slot, source, label, title in (
        ('main', 'mainhand', 'SelectedItem', 'основную руку', 'Основная рука'),
        ('offhand', 'offhand', 'equipment.offhand', 'вторую руку', 'Вторая рука'),
    ):
        pack.function(f'shulker/read_{hand}',
                      f'execute unless items entity @s weapon.{slot} {boxes} run return run tellraw @s {{"text":"Возьми шалкер в {label}.","color":"gray"}}',
                      f'data modify storage {storage} slots set value []',
                      f'data modify storage {storage} slots set from entity @s {source}.components."minecraft:container"',
                      'function rimvisuals:shulker/build',
                      f'function rimvisuals:shulker/show_{hand} with storage {storage}',
                      'function rimvisuals:shulker/clear')
        pack.function(f'shulker/show_{hand}', shulker_dialog(f'Содержимое шалкера · {title}'))
    pack.function('shulker/clear',
                  *(f'execute if data storage {storage} {field} run data remove storage {storage} {field}'
                    for field in ('slots', 'body', 'row', 'args', 'name')))
    pack.function('shulker/build',
                  f'data modify storage {storage} body set value []',
                  *(f'execute if data storage {storage} slots[{{slot:{index}}}].item.id run function rimvisuals:shulker/row_{index}'
                    for index in range(27)),
                  f'execute unless data storage {storage} body[0] run data modify storage {storage} body append value {{type:"minecraft:plain_message",contents:{{text:"Пусто",color:"gray"}}}}')
    for index in range(27):
        pack.function(f'shulker/row_{index}',
                      f'data modify storage {storage} args set value {{index:{index},slot:{index + 1}}}',
                      f'function rimvisuals:shulker/project with storage {storage} args')

    source = 'slots[{slot:$(index)}].item'
    original = f'{source}.components'
    rendered = 'row.item.components'
    pack.function('shulker/project',
                  f'$data modify storage {storage} row set value {{type:"minecraft:item",item:{{id:"minecraft:air",count:1}},'
                  'show_tooltip:true,height:19,description:{contents:{text:"Ячейка $(slot)",color:"gray"},width:120}}',
                  *(f'$execute if data storage {storage} {source}.{field} run data modify storage {storage} row.item.{field} set from storage {storage} {source}.{field}'
                    for field in ('id', 'count')),
                  *(f'$execute if data storage {storage} {original}."{key}" run data modify storage {storage} {rendered}."{key}" set from storage {storage} {original}."{key}"'
                    for field in SHULKER_TOOLTIP_FIELDS for key in (f'minecraft:{field}', f'!minecraft:{field}')),
                  *(f'$execute if data storage {storage} {original}."minecraft:{field}" run function rimvisuals:shulker/{field} with storage {storage} args'
                    for field in ('enchantments', 'stored_enchantments', 'custom_name', 'item_name')),
                  f'$execute if data storage {storage} {original}."minecraft:tooltip_display".hide_tooltip run data modify storage {storage} {rendered}."minecraft:tooltip_display".hide_tooltip set from storage {storage} {original}."minecraft:tooltip_display".hide_tooltip',
                  f'$execute if data storage {storage} {original}."minecraft:tooltip_display".hidden_components run function rimvisuals:shulker/hidden_components with storage {storage} args',
                  f'data modify storage {storage} body append from storage {storage} row')
    for field in ('enchantments', 'stored_enchantments', 'hidden_components'):
        relative = f'"minecraft:{field}"' if field != 'hidden_components' else '"minecraft:tooltip_display".hidden_components'
        pack.function(f'shulker/{field}',
                      f'$execute store result score #rv_shulker_meta rv.var run data get storage {storage} {original}.{relative}',
                      f'$execute if score #rv_shulker_meta rv.var matches 1..64 run data modify storage {storage} {rendered}.{relative} set from storage {storage} {original}.{relative}')
    for field in ('custom_name', 'item_name'):
        key = f'"minecraft:{field}"'
        name = f'{original}.{key}'
        pack.function(f'shulker/{field}',
                      f'data modify storage {storage} name set value {{}}',
                      f'$data modify storage {storage} name.raw set from storage {storage} {name}',
                      f'$execute if data storage {storage} {name}.text run data modify storage {storage} name.raw set from storage {storage} {name}.text',
                      'function rimvisuals:shulker/plain_name',
                      f'execute if data storage {storage} name.safe run data modify storage {storage} {rendered}.{key} set from storage {storage} name.safe')
    # Normalize a literal string or just the text field of a rich name. Comparing the converted
    # value with the original rejects compounds, lists and other non-string component shapes.
    pack.function('shulker/plain_name',
                  f'data modify storage {storage} name.safe set string storage {storage} name.raw',
                  f'execute unless data storage {storage} name.safe run return 0',
                  f'execute store result score #rv_shulker_length rv.var run data get storage {storage} name.safe',
                  f'execute store success score #rv_shulker_converted rv.var run data modify storage {storage} name.raw set from storage {storage} name.safe',
                  f'execute unless score #rv_shulker_length rv.var matches 1..120 run data remove storage {storage} name.safe',
                  f'execute if score #rv_shulker_converted rv.var matches 1 run data remove storage {storage} name.safe')
    pack.function('shulker/show', shulker_dialog('Содержимое шалкера'))


def shulker_dialog(title):
    return f'$dialog show @s {{type:"minecraft:notice",title:"{title}",body:$(body),pause:false,action:{{label:"Закрыть"}}}}'
