"""Original Eclipse Warden kill scene for the 1.21.11 display pipeline."""

import math


def build_warden_models(pack, cuboid, make_model):
    body = [
        cuboid([4, .4, 4], [12, 3.2, 12], 'dark', up='teal_shadow'),
        cuboid([5.5, 3.8, 5.7], [7.5, 11.8, 10.3], 'coat', east='teal_shadow'),
        cuboid([8.5, 3.8, 5.7], [10.5, 11.8, 10.3], 'coat', west='teal_shadow'),
        cuboid([4.25, 10.5, 5.15], [11.75, 20, 10.9], 'fold', south='ink'),
        cuboid([7.05, 13.2, 10.85], [8.95, 19.05, 11.5], 'teal'),
        cuboid([5.3, 14.25, 10.8], [10.7, 15.55, 11.32], 'edge'),
        cuboid([5.85, 18.9, 5.6], [10.15, 23.4, 10.6], 'coat', south='dark'),
        cuboid([6.15, 20.78, 10.54], [9.85, 21.64, 11.05], 'teal'),
        cuboid([5.4, 23.2, 6.4], [6.55, 27.5, 9.15], 'steel', up='edge'),
        cuboid([9.45, 23.2, 6.4], [10.6, 27.5, 9.15], 'steel', up='edge'),
        cuboid([1.7, 16.95, 5.0], [4.5, 20.1, 11.15], 'steel', down='teal_shadow'),
        cuboid([11.5, 16.95, 5.0], [14.3, 20.1, 11.15], 'steel', down='teal_shadow'),
        cuboid([1.95, 9.6, 6.5], [3.85, 15.5, 9.5], 'ink', south='teal'),
        cuboid([12.15, 9.6, 6.5], [14.05, 15.5, 9.5], 'ink', south='teal'),
    ]
    halo = []
    for index in range(8):
        angle = math.tau * index / 8
        x, z = 8 + 9.4 * math.cos(angle), 8 + 9.4 * math.sin(angle)
        halo.append(cuboid([x - .67, 8, z - .67], [x + .67, 10.4, z + .67],
                           'teal' if index % 2 else 'edge', down='teal_shadow'))
    make_model(pack, 'eclipse_warden', body)
    make_model(pack, 'eclipse_halo', halo)


def halo_transform(scale, height, angle):
    half = math.radians(angle) / 2
    return (f'{{translation:[0f,{height}f,0f],scale:[{scale}f,{scale}f,{scale}f],'
            f'left_rotation:[0f,{math.sin(half):.6f}f,0f,{math.cos(half):.6f}f],right_rotation:[0f,0f,0f,1f]}}')


def build_warden_scene(pack, display_item, transform, paint_ring):
    nearby = '@a[distance=..40,gamemode=!spectator]'
    pack.function('warden/start',
                  'execute store result score #warden_bodies rv.var if entity @e[type=minecraft:item_display,tag=rv.warden_body,distance=..52]',
                  'execute if score #warden_bodies rv.var matches 8.. run return 0',
                  'execute summon minecraft:item_display run function rimvisuals:warden/body',
                  'execute summon minecraft:item_display run function rimvisuals:warden/halo',
                  f'playsound minecraft:block.amethyst_block.chime player {nearby} ~ ~ ~ 0.45 0.78')
    scenes = (
        ('body', 'eclipse_warden', transform(.035,(0,-.15,0),-9),
         tuple((age, duration, transform(scale,(0,height,0),angle)) for age,duration,scale,height,angle in (
             (1,7,.88,.68,-7), (9,5,1.05,.82,1), (15,6,.98,.77,0),
             (23,6,1.03,.82,2), (32,12,.018,1.20,-14),
         ))),
        ('halo', 'eclipse_halo', halo_transform(.05,.44,0),
         tuple((age, duration, halo_transform(scale,height,angle)) for age,duration,scale,height,angle in (
             (1,7,.62,.75,60), (9,5,.93,1.10,132), (15,6,1.14,1.59,203),
             (22,8,1.88,1.85,288), (31,12,.02,2.30,373),
         ))),
    )
    for part, model, start, poses in scenes:
        pack.function(f'warden/{part}',
                      f'tag @s add rv.warden_{part}', 'tp @s ~ ~ ~ ~ 0',
                      'scoreboard players set @s rv.age 0',
                      f'data merge entity @s {{billboard:"fixed",item_display:"none",item:{display_item(model)},view_range:1.5f,brightness:{{block:12,sky:14}},transformation:{start}}}')
        beats = ()
        if part == 'body':
            beats = (
                'execute if score @s rv.age matches 4 run function rimvisuals:warden/ring_start',
                'execute if score @s rv.age matches 22 run function rimvisuals:warden/ring_pulse',
                'execute if score @s rv.age matches 27 run function rimvisuals:warden/ring_outer',
                f'execute if score @s rv.age matches 22 run playsound minecraft:block.amethyst_cluster.break player {nearby} ~ ~ ~ 0.62 0.86',
                f'execute if score @s rv.age matches 33..42 run particle minecraft:reverse_portal ~ ~1.1 ~ .43 .28 .43 .048 3 normal {nearby}',
            )
        pack.function(f'warden/{part}_tick', 'scoreboard players add @s rv.age 1',
                      *(f'execute if score @s rv.age matches {age} run data merge entity @s {{start_interpolation:0,interpolation_duration:{duration},transformation:{pose}}}'
                        for age,duration,pose in poses), *beats, 'execute if score @s rv.age matches 46.. run kill @s')
    for name, radius, hue, scale, points in (
        ('start', .67, (.12,.55,.57), .69, 16),
        ('pulse', 1.24, (.53,.98,.84), .88, 24),
        ('outer', 2.08, (.16,.70,.64), .43, 26),
    ):
        pack.function(f'warden/ring_{name}', *paint_ring(radius, hue, scale, points))
