"""Local snowfall and moving ribbons built with vanilla particles."""

from math import sin


def build_winter(pack, number):
    pack.json('data/rimvisuals/predicate/open_sky.json', {
        'condition':'minecraft:location_check', 'predicate':{'can_see_sky':True},
    })
    pack.function('winter/view',
                  'execute unless dimension minecraft:overworld run return 0',
                  'execute positioned ~ ~1.6 ~ unless predicate rimvisuals:open_sky run return 0',
                  'function rimvisuals:tune/winter_prepare',
                  'execute if entity @s[tag=rv.snow_on] run function rimvisuals:winter/snow with storage rimvisuals:winter',
                  'execute if entity @s[tag=rv.aurora_on] run function rimvisuals:winter/aurora')
    pack.function('winter/snow',
                  '$particle minecraft:snowflake ~ ~4.4 ~ 6.2 2.3 6.2 0.017 $(density) normal @s',
                  'particle minecraft:snowflake ~ ~2.1 ~ 2.3 1.1 2.3 0.012 4 normal @s')

    pack.function('winter/aurora', 'scoreboard players operation #aurora_frame rv.var = #ambience_tick rv.var',
                  'scoreboard players operation #aurora_frame rv.var %= #twelve rv.var',
                  *(f'execute if score #aurora_frame rv.var matches {phase * 3}..{phase * 3 + 2} run function rimvisuals:winter/ribbon_{phase} with storage rimvisuals:winter'
                    for phase in range(4)))
    for phase in range(4):
        commands = []
        for ribbon, tint in enumerate(('high', 'low')):
            for point in range(11):
                x = (point - 5) * 2.4 + (phase % 2) * 0.9
                y = 10.7 + ribbon * 2.0 + sin(point * .53 + phase * .55 + ribbon * .8) * 1.2
                z = -17.1 + abs(x) * .12 - ribbon * 1.7
                position = ' '.join(f'~{number(value)}' for value in (x, y, z))
                color = f'from_color:$({tint}),to_color:$(haze),scale:$(strength)'
                commands.append(f'$particle minecraft:dust_color_transition{{{color}}} {position} 0.45 0.27 0.45 0.02 2 normal @s')
        pack.function(f'winter/ribbon_{phase}', *commands)
