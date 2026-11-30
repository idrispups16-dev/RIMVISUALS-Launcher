"""Vanilla advancement triggers and timed particles for combat and trails."""


def build_combat(pack, paint_ring):
    for name, damage in (
        ('hit', {'blocked': False, 'taken': {'min': 0.001}}),
        ('mace', {'blocked': False, 'taken': {'min': 0.001},
                  'type': {'tags': [{'id': 'minecraft:mace_smash', 'expected': True}]}}),
    ):
        pack.json(f'data/rimvisuals/advancement/{name}.json', {
            'criteria': {'impact': {'trigger': 'minecraft:player_hurt_entity',
                                    'conditions': {'damage': damage}}},
            'rewards': {'function': f'rimvisuals:combat/{name}_event'},
        })

    pack.function('combat/hit_event', 'advancement revoke @s only rimvisuals:hit',
                  'execute if entity @s[tag=rv.no_hit,tag=rv.no_blood,tag=!rv.last_focus_on] run return 0',
                  'scoreboard players set #combat_kind rv.var 0', 'function rimvisuals:combat/locate')
    pack.function('combat/mace_event', 'advancement revoke @s only rimvisuals:mace',
                  'execute if entity @s[tag=rv.no_mace] run return 0',
                  'scoreboard players set #combat_kind rv.var 1', 'function rimvisuals:combat/locate')
    combat_variants(pack)
    pack.function(
        'combat/locate',
        'tag @s add rv.combat_source',
        'scoreboard players set #hit_found rv.var 0',
        'execute at @s as @e[distance=..52,nbt={HurtTime:10s},sort=nearest] at @s if score #hit_found rv.var matches 0 if function rimvisuals:combat/source run function rimvisuals:combat/candidate',
        'execute if score #hit_found rv.var matches 0 at @s rotated ~ 0 positioned ^ ^ ^2.5 run function rimvisuals:combat/emit',
        'tag @s remove rv.combat_source',
    )
    pack.function('combat/source', 'execute on attacker if entity @s[tag=rv.combat_source] run return 1', 'return 0')
    pack.function('combat/candidate',
                  'execute if score #combat_kind rv.var matches 0 if function rimvisuals:world/last_focus_enabled run function rimvisuals:world/last_focus_record',
                  'execute on attacker run function rimvisuals:combat/emit')
    pack.function(
        'combat/emit', 'scoreboard players set #hit_found rv.var 1',
        'execute if score #combat_kind rv.var matches 0 unless entity @s[tag=rv.no_hit] positioned ~ ~0.95 ~ run function rimvisuals:combat/flash_place',
        'execute if score #combat_kind rv.var matches 0 unless entity @s[tag=rv.no_blood] positioned ~ ~0.78 ~ summon minecraft:marker run function rimvisuals:combat/blood_start',
        'execute if score #combat_kind rv.var matches 1 summon minecraft:marker run function rimvisuals:combat/mace_start',
        'execute if score #combat_kind rv.var matches 2 positioned ~ ~0.9 ~ run function rimvisuals:combat/sharpness_emit',
        'execute if score #combat_kind rv.var matches 3 positioned ~ ~0.9 ~ run function rimvisuals:combat/critical_emit',
    )
    pack.function('combat/flash_place', 'function rimvisuals:tune/hit_prepare',
                  'execute summon minecraft:marker run function rimvisuals:combat/flash_start')
    pack.function('combat/flash_particles',
                  '$particle minecraft:entity_effect{color:$(argb)} ~ ~ ~ $(spread) $(spread) $(spread) 0.08 $(count) force @a[distance=..40]',
                  '$particle minecraft:dust{color:"$(color)",scale:$(size)} ~ ~ ~ $(spread) $(spread) $(spread) 0.035 4 normal @a[distance=..36]')

    for name, counter, first, keyframes in (
        ('flash', '#hits',
         ('function rimvisuals:combat/flash_particles with storage rimvisuals:tuning',),
         [(2, .29, (.88, .87, 1.0), .91, 12), (5, .51, (.43, .69, .97), .65, 16),
          (8, .71, (.49, .48, .89), .34, 11)]),
        ('blood', '#blood',
         ('particle minecraft:dust{color:[0.77,0.04,0.10],scale:0.80} ~ ~ ~ 0.16 0.17 0.16 0.07 13 force @a[distance=..40]',),
         [(2, .18, (.85, .07, .15), .84, 8), (5, .34, (.62, .06, .14), .65, 10),
          (8, .47, (.38, .04, .10), .33, 7)]),
        ('mace', '#smashes',
         ('particle minecraft:cloud ~ ~0.16 ~ 0.25 0.07 0.25 0.13 15 force @a[distance=..40]',
          'playsound minecraft:block.amethyst_block.resonate player @a[distance=..18] ~ ~ ~ 0.4 0.68'),
         [(2, .42, (.94, .66, .34), 1.03, 16), (5, .88, (.94, .73, .52), .91, 24),
          (8, 1.39, (.70, .59, .40), .67, 28), (11, 1.83, (.56, .49, .41), .40, 22),
          (14, 2.12, (.41, .39, .36), .29, 18)]),
    ):
        pack.function(f'combat/{name}_start', f'tag @s add rv.{name}',
                      'scoreboard players set @s rv.age 0',
                      f'scoreboard players add {counter} rv.var 1', *first)
        gates = []
        for tick, radius, color, size, count in keyframes:
            wave = f'combat/{name}_{tick}'
            pack.function(wave, *paint_ring(radius, color, size, count))
            gates.append(f'execute if score @s rv.age matches {tick} run function rimvisuals:{wave}')
        pack.function(f'combat/{name}_tick', 'scoreboard players add @s rv.age 1', *gates,
                      f'execute if score @s rv.age matches {keyframes[-1][0] + 2}.. run kill @s')

    pack.function('trail/player',
                  'execute if score @s rv.sprint > @s rv.sprint_old unless entity @s[tag=rv.no_trails] run particle minecraft:dust{color:[0.42,0.78,0.75],scale:0.65} ~ ~0.14 ~ 0.1 0.04 0.1 0.025 3 normal @a[distance=..32]',
                  'scoreboard players operation @s rv.sprint_old = @s rv.sprint')
    pack.json('data/rimvisuals/tags/entity_type/traced_projectiles.json', {'values': [
        '#minecraft:impact_projectiles', 'minecraft:shulker_bullet', 'minecraft:llama_spit', 'minecraft:experience_bottle',
        *({'id':f'minecraft:{potion}', 'required':False} for potion in ('potion', 'splash_potion', 'lingering_potion')),
    ]})
    for key, selector in (('pearl','type=minecraft:ender_pearl'),('proj','type=#rimvisuals:traced_projectiles,nbt=!{inGround:1b}')):
        pack.function(f'trail/{key}_view', f'function rimvisuals:tune/{key}_prepare',
                      'scoreboard players set #trail_budget rv.var 8',
                      'tag @s add rv.trail_viewer',
                      f'execute as @e[{selector},distance=..28,sort=nearest,limit=24] at @s if score #trail_budget rv.var matches 1.. if function rimvisuals:trail/visible run function rimvisuals:trail/draw',
                      'tag @s remove rv.trail_viewer')
    pack.function('trail/visible', 'execute if score #audience rv.var matches 2 run return 1',
                  'execute on origin if entity @s[tag=rv.trail_viewer] run return 1', 'return 0')
    pack.function('trail/draw', 'scoreboard players remove #trail_budget rv.var 1',
                  'function rimvisuals:trail/particle with storage rimvisuals:tuning')
    pack.function('trail/particle',
                  '$particle minecraft:dust{color:"$(color)",scale:$(size)} ~ ~ ~ 0.05 0.05 0.05 0.01 $(count) normal @a[tag=rv.trail_viewer,distance=..32]')


def combat_variants(pack):
    direct_melee = {'is_direct':True, 'tags':[{'id':'rimvisuals:melee', 'expected':True}, {'id':'minecraft:mace_smash', 'expected':False}]}
    pack.json('data/rimvisuals/predicate/critical_motion.json', {
        'condition':'minecraft:all_of', 'terms':[
            {'condition':'minecraft:entity_properties', 'entity':'this', 'predicate':{
                'flags':{'is_on_ground':False,'is_in_water':False,'is_fall_flying':False,'is_sprinting':False,'is_flying':False},
                'movement':{'fall_distance':{'min':.01}},
            }},
            {'condition':'minecraft:inverted', 'term':{'condition':'minecraft:entity_properties', 'entity':'this',
                                                       'predicate':{'effects':{'minecraft:blindness':{}}}}},
        ],
    })
    for name in ('sharpness', 'critical'):
        pack.json(f'data/rimvisuals/advancement/{name}.json', {
            'criteria':{'impact':{'trigger':'minecraft:player_hurt_entity', 'conditions':{
                'damage':{'blocked':False, 'taken':{'min':.001}, 'type':direct_melee},
            }}},
            'rewards':{'function':f'rimvisuals:combat/{name}_event'},
        })
    pack.function('combat/critical_event', 'advancement revoke @s only rimvisuals:critical',
                  'execute if entity @s[tag=rv.crit_on] at @s if predicate rimvisuals:critical_motion unless block ~ ~ ~ #minecraft:climbable if function rimvisuals:combat/critical_ready run function rimvisuals:combat/critical_start',
                  'scoreboard players operation @s rv.melee_at = #melee_time rv.var')
    pack.function('combat/critical_ready',
                  'execute unless score @s rv.melee_at matches 0.. run return 1',
                  'scoreboard players operation #crit_ticks rv.var = #melee_time rv.var',
                  'scoreboard players operation #crit_ticks rv.var -= @s rv.melee_at',
                  'execute if score #crit_ticks rv.var matches 0 run return 0',
                  'execute if score #crit_ticks rv.var matches ..-1 run return 1',
                  'execute if score #crit_ticks rv.var matches 201.. run scoreboard players set #crit_ticks rv.var 201',
                  'execute store result score #crit_speed rv.var run attribute @s minecraft:attack_speed get 1000',
                  'return run function rimvisuals:combat/critical_threshold')
    pack.function('combat/critical_threshold',
                  'scoreboard players operation #crit_ticks rv.var *= #two rv.var',
                  'scoreboard players add #crit_ticks rv.var 1',
                  'scoreboard players operation #crit_ticks rv.var *= #crit_speed rv.var',
                  'execute if score #crit_ticks rv.var matches 36000.. run return 1', 'return 0')
    pack.function('combat/critical_start', 'scoreboard players set #combat_kind rv.var 3', 'function rimvisuals:combat/locate')
    pack.function('combat/critical_emit',
                  'function rimvisuals:tune/crit_prepare',
                  'function rimvisuals:combat/critical_particles with storage rimvisuals:crit_fx')
    pack.function('combat/critical_particles',
                  '$particle minecraft:entity_effect{color:$(argb)} ~ ~ ~ 0.15 0.17 0.15 0.09 $(count) normal @s',
                  '$particle minecraft:dust{color:$(rgb),scale:$(size)} ~ ~ ~ 0.18 0.20 0.18 0.035 3 normal @s')
    pack.function('combat/sharpness_event', 'advancement revoke @s only rimvisuals:sharpness',
                  'execute unless entity @s[tag=rv.sharpness_on] run return 0',
                  'function rimvisuals:combat/sharpness_level',
                  'execute if score #sharpness rv.var matches 1.. run function rimvisuals:combat/sharpness_start')
    pack.function('combat/sharpness_level', 'scoreboard players set #sharpness rv.var 0',
                  *(f'execute if items entity @s weapon.mainhand *[minecraft:enchantments~[{{enchantments:"minecraft:sharpness",levels:{{min:{level}}}}}]] run scoreboard players set #sharpness rv.var {level}'
                    for level in range(1, 6)))
    pack.function('combat/sharpness_start', 'scoreboard players set #combat_kind rv.var 2', 'function rimvisuals:combat/locate')
    pack.function('combat/sharpness_emit',
                  *(f'execute if score #sharpness rv.var matches {level} run particle minecraft:enchanted_hit ~ ~ ~ .22 .23 .22 0.15 {4 + 3 * level} normal @a[distance=..36]'
                    for level in range(1, 6)))
    pack.function('combat/damage_particles',
                  'particle minecraft:damage_indicator ~ ~0.85 ~ 0.17 0.17 0.17 0.055 6 normal @s')
