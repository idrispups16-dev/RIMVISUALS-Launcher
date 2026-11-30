"""Minimum light on the first-person faces of vanilla tools."""


HAND_LIGHT_PACK = 'RIMVISUALS-Hand-Lighting-1.21.11.zip'
MATERIALS = ('wooden', 'stone', 'copper', 'iron', 'golden', 'diamond', 'netherite')
TOOLS = ('sword', 'pickaxe', 'axe', 'shovel', 'hoe')


def hand_lighting_pack(pack_type):
    pack = pack_type(HAND_LIGHT_PACK, [75, 0], 'RIMVISUALS · Hand Lighting · инструменты от первого лица')
    poses = {
        f'firstperson_{side}hand': {'rotation': [0, -90 * direction, 25 * direction],
                                  'translation': [1.13, 3.2, 1.13], 'scale': [.68, .68, .68]}
        for side, direction in (('right', 1), ('left', -1))
    }
    pack.json('assets/rimvisuals/models/item/hand_light/plane.json', {
        'gui_light': 'front', 'display': poses,
        'elements': [{
            'from': [0, 0, 7.5], 'to': [16, 16, 8.5], 'light_emission': 15,
            'faces': {
                'south': {'uv': [0, 0, 16, 16], 'texture': '#layer0'},
                'north': {'uv': [16, 0, 0, 16], 'texture': '#layer0'},
            },
        }],
    })
    for material in MATERIALS:
        for tool in TOOLS:
            name = f'{material}_{tool}'
            original = {'type': 'minecraft:model', 'model': f'minecraft:item/{name}'}
            emissive = {'type': 'minecraft:model', 'model': f'rimvisuals:item/hand_light/{name}'}
            pack.json(f'assets/rimvisuals/models/item/hand_light/{name}.json', {
                'parent': 'rimvisuals:item/hand_light/plane',
                'textures': {'layer0': f'minecraft:item/{name}', 'particle': '#layer0'},
            })
            pack.json(f'assets/minecraft/items/{name}.json', {'model': {
                'type': 'minecraft:select', 'property': 'minecraft:display_context', 'fallback': original,
                'cases': [{'when': f'firstperson_{side}hand', 'model': {
                    'type': 'minecraft:select', 'property': 'minecraft:main_hand', 'fallback': original,
                    'cases': [{'when': main, 'model': emissive} for main in ('left', 'right')],
                }} for side in ('left', 'right')],
            }})
    return pack
