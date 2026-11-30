"""Depth-tested size guides for supported living crosshair targets."""

from vanilla_fx_controls import button, dialog


GROUPS = (
    ('minecraft:zombie minecraft:husk minecraft:drowned minecraft:villager', .60, 1.95),
    ('minecraft:skeleton minecraft:stray', .60, 1.99),
    ('minecraft:creeper', .60, 1.70),
    ('minecraft:pig', .90, .90),
    ('minecraft:cow minecraft:mooshroom', .90, 1.40),
    ('minecraft:sheep', .90, 1.30),
    ('minecraft:chicken', .40, .70),
)
RECEIVER = '@a[tag=rv.watch_source,tag=rv.hitbox_on,limit=1]'
STORAGE = 'rimvisuals:hitbox_fx'
OUTLINE_TEAM = 'rv_ol_29fbc'
OUTLINE_COLORS = (
    ('white', 'Белый'), ('aqua', 'Голубой'), ('gold', 'Золотой'),
    ('light_purple', 'Сиреневый'), ('red', 'Красный'), ('green', 'Зелёный'),
    ('blue', 'Синий'),
)
OUTLINE_VIEWER = '@a[gamemode=!spectator,tag=rv.fx_link,tag=rv.outline_on,limit=1]'
GLOW_EFFECT = 'effect give @s minecraft:glowing 1 0 true'


def outline_objectives():
    yield 'rv.set_outline', 'trigger'
    yield 'rv.t_outline', 'dummy'


def build_outline(pack):
    last = len(OUTLINE_COLORS)
    pack.json('data/rimvisuals/dialog/outline_color.json', dialog('Entity Outline · цвет', [
        *(button({'text': name, 'color': color}, 'Цвет контура для мобов без команды',
                 f'/trigger rv.set_outline set {slot}') for slot, (color, name) in enumerate(OUTLINE_COLORS, 1)),
        button('Текущий цвет', 'Показать выбранный цвет в чате', '/trigger rv.set_outline set 99'),
    ]))
    pack.function('hitbox/outline_sample',
                  'execute store result score #outline_players rv.var if entity @a',
                  'scoreboard players set #rv_outline_choice rv.var 1',
                  f'execute if score #outline_players rv.var matches 1 as {OUTLINE_VIEWER} run function rimvisuals:hitbox/outline_choice')
    pack.function('hitbox/outline_choice',
                  'scoreboard players set #rv_outline_choice rv.var 1',
                  f'execute if score @s rv.t_outline matches 1..{last} run scoreboard players operation #rv_outline_choice rv.var = @s rv.t_outline')
    pack.function('hitbox/outline_status',
                  'function rimvisuals:hitbox/outline_choice',
                  *(f'execute if score #rv_outline_choice rv.var matches {slot} run tellraw @s {{"text":"Entity Outline · {name}","color":"{color}"}}'
                    for slot, (color, name) in enumerate(OUTLINE_COLORS, 1)))
    pack.function('hitbox/outline_select',
                  'scoreboard players operation #rv_outline_setting rv.var = @s rv.set_outline',
                  'scoreboard players set @s rv.set_outline 0',
                  'execute if score #rv_outline_setting rv.var matches 99 run return run function rimvisuals:hitbox/outline_status',
                  f'execute unless score #rv_outline_setting rv.var matches 1..{last} run return 0',
                  'scoreboard players operation @s rv.t_outline = #rv_outline_setting rv.var',
                  'function rimvisuals:hitbox/outline_status')
    pack.function('hitbox/outline_tick',
                  'execute as @a[scores={rv.set_outline=1..}] run function rimvisuals:hitbox/outline_select',
                  'scoreboard players set @a[scores={rv.set_outline=..-1}] rv.set_outline 0',
                  'scoreboard players enable @a rv.set_outline',
                  'execute unless score #rv_outline_owned rv.var matches 1 run return 0',
                  'execute store result score #outline_players rv.var if entity @a',
                  'execute unless score #outline_players rv.var matches 1 run return run function rimvisuals:hitbox/outline_reset',
                  f'execute unless entity {OUTLINE_VIEWER} run return run function rimvisuals:hitbox/outline_reset',
                  'scoreboard players remove #rv_outline_lease rv.var 1',
                  'execute if score #rv_outline_lease rv.var matches ..0 run function rimvisuals:hitbox/outline_reset')
    pack.function('hitbox/glow_eligible',
                  'execute if entity @s[type=minecraft:player] run return 0',
                  'execute unless data entity @s Health run return 0',
                  'execute if data entity @s {Health:0.0f} run return 0',
                  'execute if data entity @s {Glowing:1b} run return 0',
                  'execute if data entity @s active_effects[{id:"minecraft:glowing"}] run return 0',
                  'return 1')
    pack.function('hitbox/native_glow',
                  f'execute if function rimvisuals:hitbox/glow_eligible run {GLOW_EFFECT}')
    pack.function('hitbox/outline',
                  'execute unless score #outline_players rv.var matches 1 run return 0',
                  'execute unless function rimvisuals:hitbox/glow_eligible run return 0',
                  f'execute if entity @s[team=] if score #rv_outline_choice rv.var matches 2..{last} run function rimvisuals:hitbox/outline_claim',
                  GLOW_EFFECT)
    # Lazily create a single-member team. Keeping the lease global also covers unloaded mobs.
    # A pre-existing team collision falls back to regular glow without touching that team.
    pack.function('hitbox/outline_claim',
                  'execute unless entity @s[type=!minecraft:player,team=] run return 0',
                  'function rimvisuals:hitbox/outline_reset',
                  f'execute store success score #rv_outline_owned rv.var run team add {OUTLINE_TEAM}',
                  'execute unless score #rv_outline_owned rv.var matches 1 run return 0',
                  'scoreboard players set #rv_outline_lease rv.var 20',
                  *(f'execute if score #rv_outline_choice rv.var matches {slot} run team modify {OUTLINE_TEAM} color {color}'
                    for slot, (color, _) in enumerate(OUTLINE_COLORS, 1) if slot != 1),
                  f'team join {OUTLINE_TEAM} @s')
    pack.function('hitbox/outline_reset',
                  'execute if score #rv_outline_owned rv.var matches 1 run function rimvisuals:hitbox/outline_release',
                  'scoreboard players set #rv_outline_owned rv.var 0',
                  'scoreboard players set #rv_outline_lease rv.var 0')
    # An administrator can repurpose a team. Skip removal if it has unexpected members.
    pack.function('hitbox/outline_release',
                  f'execute if entity @a[team={OUTLINE_TEAM}] run return 0',
                  f'execute store result score #rv_outline_members rv.var run team list {OUTLINE_TEAM}',
                  f'execute if score #rv_outline_members rv.var matches 0..1 run team remove {OUTLINE_TEAM}')


def build_hitbox(pack):
    build_outline(pack)
    pack.json('data/rimvisuals/predicate/hitbox_baby.json', {
        'condition':'minecraft:entity_properties', 'entity':'this', 'predicate':{'flags':{'is_baby':True}},
    })
    pack.json('data/rimvisuals/predicate/hitbox_horizontal.json', {
        'condition':'minecraft:any_of', 'terms':[
            {'condition':'minecraft:entity_properties','entity':'this','predicate':{'flags':{flag:True}}}
            for flag in ('is_swimming','is_fall_flying')],
    })
    choices = [
        'execute if entity @s[type=minecraft:player] if predicate rimvisuals:hitbox_horizontal run return run function rimvisuals:hitbox/box_1',
        'execute if entity @s[type=minecraft:player] if predicate rimvisuals:crouching run return run function rimvisuals:hitbox/box_2',
        'execute if entity @s[type=minecraft:player] run return run function rimvisuals:hitbox/box_3',
    ]
    shapes = [(.60,.60), (.60,1.50), (.60,1.80)]
    for index, (types, width, height) in enumerate(GROUPS, 1):
        tag = f'hitbox_group_{index}'
        pack.json(f'data/rimvisuals/tags/entity_type/{tag}.json', {'values':types.split()})
        shapes.extend(((width / 2,height / 2),(width,height)))
        marker = len(shapes)
        choices.extend((
            f'execute if entity @s[type=#rimvisuals:{tag}] if predicate rimvisuals:hitbox_baby run return run function rimvisuals:hitbox/box_{marker-1}',
            f'execute if entity @s[type=#rimvisuals:{tag}] run return run function rimvisuals:hitbox/box_{marker}',
        ))
    pack.function('hitbox/render', 'execute if data entity @s {Health:0.0f} run return 0',
                  'scoreboard players set #box_subjects rv.var 1',
                  f'data modify storage {STORAGE} rgb set value 10207983',
                  f'data modify storage {STORAGE} size set value .43d',
                  f'execute as {RECEIVER} run function rimvisuals:tune/hitbox_prepare',
                  'execute if score #box_subjects rv.var matches 2 unless entity @s[type=minecraft:player] run return 0',
                  'execute if score #box_subjects rv.var matches 3 if entity @s[type=minecraft:player] run return 0',
                  'execute store result score #box_entity_scale rv.var run attribute @s minecraft:scale get 1000',
                  'execute unless score #box_entity_scale rv.var matches 62..16000 run return 0',
                  *choices, 'return 0')
    for index, (width,height) in enumerate(shapes, 1):
        pack.function(f'hitbox/box_{index}',
                      f'scoreboard players set #box_radius rv.var {round(width * 500)}',
                      f'scoreboard players set #box_height rv.var {round(height * 1000)}',
                      'function rimvisuals:hitbox/dimensions', f'return {index}')
    pack.function('hitbox/dimensions',
                  'scoreboard players operation #box_radius rv.var *= #box_entity_scale rv.var',
                  'scoreboard players operation #box_height rv.var *= #box_entity_scale rv.var',
                  *(f'execute store result storage {STORAGE} {key} double {scale} run scoreboard players get #{score} rv.var'
                    for key, scale, score in (
                        ('radius', '0.000001', 'box_radius'), ('half', '0.0000005', 'box_radius'),
                        *((f'h{part}', f'{part / 8_000_000:.9f}', 'box_height') for part in range(1, 9)),
                    )),
                  f'function rimvisuals:hitbox/edges with storage {STORAGE}')
    axis = ('-$(radius)', '-$(half)', '0', '$(half)', '$(radius)')
    extents = axis[0], axis[-1]
    top = '$(h8)'
    points = {(x, y, z) for y in ('0', top) for x in axis for z in extents}
    points.update((x, y, z) for y in ('0', top) for x in extents for z in axis)
    points.update((x, f'$(h{part})', z) for x in extents for z in extents for part in range(1, 8))
    pack.function('hitbox/edges',
                  *(f'$particle minecraft:dust{{color:$(rgb),scale:$(size)}} ~{x} ~{y} ~{z} 0 0 0 0 1 normal {RECEIVER}'
                    for x,y,z in sorted(points)))
