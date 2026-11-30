"""Footprints dropped on supported surfaces by vanilla movement statistics."""

FOOT_MODELS = ('snow_left', 'snow_right', 'earth_left', 'earth_right')
TREAD = (
    '................', '................', '.....++##+......', '....+#####+.....',
    '....##++###.....', '....+#####+.....', '.....#####......', '......####......',
    '......+###......', '.......###......', '......###+......', '.....+####......',
    '.....####+......', '.....+##+.......', '................', '................',
)


def build_footprint_models(pack, png_image):
    # Stipple the tread out in stages so the fade also works with alpha-tested items.
    bayer = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
    for kind, name in enumerate(FOOT_MODELS):
        colors = {'#':(100, 122, 151), '+':(143, 164, 187)} if kind < 2 else {'#':(82, 70, 59), '+':(120, 100, 77)}
        for stage, coverage in enumerate((16, 11, 6, 2)):
            model = f'print_{name}_{stage}'
            pixels = bytearray()
            for y, row in enumerate(TREAD):
                pixels.append(0)
                for x, symbol in enumerate(row if kind % 2 == 0 else row[::-1]):
                    visible = symbol in colors and bayer[y % 4][x % 4] < coverage
                    pixels.extend((*colors.get(symbol, (0, 0, 0)), 255 if visible else 0))
            pack.entries[f'assets/rimvisuals/textures/item/{model}.png'] = png_image(pixels, 6)
            pack.json(f'assets/rimvisuals/items/{model}.json', {
                'model': {'type':'minecraft:model', 'model':f'rimvisuals:item/{model}'},
            })
            pack.json(f'assets/rimvisuals/models/item/{model}.json', {
                'ambientocclusion':False, 'textures':{'tread':f'rimvisuals:item/{model}'},
                'elements':[{'from':[0, 8, 0], 'to':[16, 8, 16], 'shade':False,
                             'faces':{'up':{'uv':[0, 0, 16, 16], 'texture':'#tread'}}}],
            })


def footprint_objectives():
    yield 'rv.walk', 'minecraft.custom:minecraft.walk_one_cm'
    yield 'rv.sneak', 'minecraft.custom:minecraft.crouch_one_cm'
    for name in ('old', 'x', 'z', 'side', 'kind', 'fade'):
        yield f'rv.print_{name}', 'dummy'


def build_footprints(pack, display_item, transform):
    pack.json('data/rimvisuals/tags/block/print_snow.json', {'values': ['minecraft:snow', 'minecraft:snow_block']})
    pack.json('data/rimvisuals/tags/block/print_soft.json', {'values': [
        '#rimvisuals:print_snow', '#minecraft:sand', '#minecraft:dirt', 'minecraft:gravel',
        'minecraft:mud', 'minecraft:clay', 'minecraft:moss_block', 'minecraft:pale_moss_block',
    ]})
    pack.json('data/rimvisuals/predicate/print_grounded.json', {
        'condition':'minecraft:entity_properties', 'entity':'this',
        'predicate':{'flags':{'is_on_ground':True, 'is_in_water':False, 'is_fall_flying':False}},
    })
    pack.function('footprint/player', 'scoreboard players set #print_distance rv.var 0',
                  *(f'execute if score @s rv.{name} matches 0.. run scoreboard players operation #print_distance rv.var += @s rv.{name}'
                    for name in ('walk', 'sneak', 'sprint')),
                  'execute unless score @s rv.print_old matches 0.. run return run function rimvisuals:footprint/remember',
                  'execute if score #print_distance rv.var < @s rv.print_old run return run function rimvisuals:footprint/remember',
                  'scoreboard players operation #print_delta rv.var = #print_distance rv.var',
                  'scoreboard players operation #print_delta rv.var -= @s rv.print_old',
                  'execute if score #print_delta rv.var matches ..55 run return 0',
                  'execute if score #print_delta rv.var matches 56..190 if predicate rimvisuals:print_grounded if block ~ ~-0.06 ~ #rimvisuals:print_soft run function rimvisuals:footprint/step',
                  'function rimvisuals:footprint/remember')
    pack.function('footprint/remember', 'scoreboard players operation @s rv.print_old = #print_distance rv.var',
                  *(f'execute store result score @s rv.print_{axis} run data get entity @s Pos[{index}] 32'
                    for axis, index in (('x', 0), ('z', 2))))
    pack.function('footprint/step', 'function rimvisuals:tune/steps_prepare',
                  'execute if score #print_surface rv.var matches 1 unless block ~ ~-0.06 ~ #rimvisuals:print_snow run return 0',
                  'scoreboard players add @s rv.print_side 1',
                  'scoreboard players operation @s rv.print_side %= #two rv.var',
                  'scoreboard players operation #print_kind rv.var = @s rv.print_side',
                  'execute unless block ~ ~-0.06 ~ #rimvisuals:print_snow run scoreboard players add #print_kind rv.var 2',
                  *(f'execute store result storage rimvisuals:footprint {axis} double 0.03125 run scoreboard players get @s rv.print_{axis}'
                    for axis in ('x', 'z')),
                  'function rimvisuals:footprint/orient with storage rimvisuals:footprint')
    pack.function('footprint/orient',
                  '$execute positioned $(x) ~ $(z) facing entity @s feet positioned as @s rotated ~ 0 run function rimvisuals:footprint/side')
    pack.function('footprint/side',
                  *(f'execute if score @s rv.print_side matches {side} positioned ^{offset} ^0.014 ^-0.13 if block ~ ~-0.07 ~ #rimvisuals:print_soft unless entity @e[type=minecraft:item_display,tag=rv.footprint,distance=..0.11] summon minecraft:item_display run function rimvisuals:footprint/place'
                    for side, offset in ((0, '-0.105'), (1, '0.105'))))
    pack.function('footprint/place', 'tag @s add rv.footprint', 'tp @s ~ ~ ~ ~ 0',
                  'scoreboard players operation @s rv.print_kind = #print_kind rv.var',
                  'scoreboard players set @s rv.print_fade 0',
                  'scoreboard players operation @s rv.age = #ambience_tick rv.var',
                  'scoreboard players operation @s rv.age += #print_life rv.var',
                  f'data merge entity @s {{billboard:"fixed",item_display:"none",view_range:0.32f,transformation:{transform(.46, (0,0,0))}}}',
                  *(f'execute if score @s rv.print_kind matches {index} run data modify entity @s item set value {display_item(f"print_{name}_0")}'
                    for index, name in enumerate(FOOT_MODELS)))
    pack.function('footprint/tick', 'scoreboard players operation #print_remaining rv.var = @s rv.age',
                  'scoreboard players operation #print_remaining rv.var -= #ambience_tick rv.var',
                  'execute if score #print_remaining rv.var matches ..0 run return run kill @s',
                  *(f'execute if score #print_remaining rv.var matches {span} unless score @s rv.print_fade matches {stage} run function rimvisuals:footprint/fade_{stage}'
                    for stage, span in ((1, '13..20'), (2, '6..12'), (3, '1..5'))))
    for stage in range(1, 4):
        pack.function(f'footprint/fade_{stage}', f'scoreboard players set @s rv.print_fade {stage}',
                      *(f'execute if score @s rv.print_kind matches {index} run data modify entity @s item.components."minecraft:item_model" set value "rimvisuals:print_{name}_{stage}"'
                        for index, name in enumerate(FOOT_MODELS)))
