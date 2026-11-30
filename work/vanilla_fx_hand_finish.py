"""Tint and emissive contour presets for real first-person item models in Java 1.21.11."""

import json
import re
import struct
from zipfile import ZipFile
import zlib


HAND_FINISH_PACK = 'RIMVISUALS-Hand-Finish-1.21.11.zip'
HAND_FINISH_DEFAULTS = {
    'tint': True, 'tintColor': '#bf8cff', 'tintStrength': 40,
    'glow': True, 'glowColor': '#ab78ff', 'glowWidth': 1,
    'main': False, 'off': False, 'level': 15,
}
HAND_FINISH_FIELDS = frozenset(HAND_FINISH_DEFAULTS)
TOOLS = tuple(f'{material}_{tool}'
              for material in ('wooden', 'stone', 'copper', 'iron', 'golden', 'diamond', 'netherite')
              for tool in ('sword', 'pickaxe', 'axe', 'shovel', 'hoe'))
ITEMS = 'assets/minecraft/items'
MODELS = 'assets/rimvisuals/models/item/hand_finish'
TEXTURES = 'assets/rimvisuals/textures/item/hand_finish'
MODEL_ID = 'rimvisuals:item/hand_finish'
PNG_HEADER = b'\x89PNG\r\n\x1a\n'
ITEM_PIXELS = 16
MASK_SCALE = 4
PADDING = 2
MASK_SIZE = (ITEM_PIXELS + 2 * PADDING) * MASK_SCALE


def _stock_item(name):
    return {'type': 'minecraft:model', 'model': f'minecraft:item/{name}'}


def _tinted_model(model, color):
    return {**model, 'tints': [{'type': 'minecraft:constant', 'value': color}]}


def _rgb(value):
    if type(value) is not str or not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
        raise ValueError('Invalid hand finish color')
    return tuple(bytes.fromhex(value[1:]))


def _item_definition(name, config):
    base = _stock_item(name)
    strength = config['tintStrength'] if config['tint'] else 0
    color = [round(255 + (channel - 255) * strength / 100) / 255 for channel in _rgb(config['tintColor'])]
    glow = None
    if config['glow']:
        glow = _tinted_model({'type': 'minecraft:model', 'model': f'{MODEL_ID}/contour_{config["glowWidth"]}/{name}'},
                             [channel / 255 for channel in _rgb(config['glowColor'])])

    def held(lit):
        body = {'type': 'minecraft:model', 'model': f'{MODEL_ID}/lit/{name}'} if lit else base
        if strength:
            body = _tinted_model(body, color)
        return {'type': 'minecraft:composite', 'models': [body, glow]} if glow else body

    unlit, lit = held(False), held(True)
    main = config['main'] and config['level'] > 0
    off = config['off'] and config['level'] > 0
    if unlit == base and not (main or off):
        return {'model': base}

    cases = []
    for side, other in (('left', 'right'), ('right', 'left')):
        chosen = unlit
        if main and off:
            chosen = lit
        elif main or off:
            chosen = {'type': 'minecraft:select', 'property': 'minecraft:main_hand', 'fallback': unlit,
                      'cases': [{'when': side if main else other, 'model': lit}]}
        cases.append({'when': f'firstperson_{side}hand', 'model': chosen})
    return {'model': {'type': 'minecraft:select', 'property': 'minecraft:display_context',
                      'cases': cases, 'fallback': base}}


def configure_hand_finish(entries, options):
    """Apply independent color, contour and optional material-light settings to a ZIP entry map."""
    if type(options) is not dict or options.keys() - HAND_FINISH_FIELDS:
        raise ValueError('Unknown hand finish setting')
    config = HAND_FINISH_DEFAULTS | options
    for key in ('tint', 'glow', 'main', 'off'):
        if type(config[key]) is not bool:
            raise ValueError(f'Invalid hand finish value for {key}')
    for key, low, high in (('tintStrength', 0, 100), ('glowWidth', 1, 2), ('level', 0, 15)):
        if type(config[key]) is not int or not low <= config[key] <= high:
            raise ValueError(f'Invalid hand finish value for {key}')
    for key in ('tintColor', 'glowColor'):
        _rgb(config[key])
    for name in TOOLS:
        path = f'{ITEMS}/{name}.json'
        if path not in entries:
            raise ValueError(f'Missing hand finish item {name}')
        entries[path] = json.dumps(_item_definition(name, config), indent=2).encode('utf-8')
        path = f'{MODELS}/lit/{name}.json'
        body = json.loads(entries[path])
        for element in body['elements']:
            element['light_emission'] = config['level']
        entries[path] = json.dumps(body, indent=2).encode('utf-8')


def _png_chunks(image):
    offset = len(PNG_HEADER)
    while offset + 12 <= len(image):
        size, kind = struct.unpack_from('>I4s', image, offset)
        yield kind, image[offset + 8:offset + 8 + size]
        offset += 12 + size


def _paeth(left, up, corner):
    prediction = left + up - corner
    return min((left, up, corner), key=lambda value: abs(prediction - value))


def _sprite_alpha(image):
    """Read the indexed and RGBA formats used by the 1.21.11 tool sprites."""
    if image[:8] != PNG_HEADER:
        raise ValueError('Expected a PNG tool sprite')
    chunks = list(_png_chunks(image))
    values = dict(chunks)
    width, height, depth, kind, compression, filter_method, interlace = struct.unpack('>IIBBBBB', values[b'IHDR'])
    if ((width, height) != (ITEM_PIXELS, ITEM_PIXELS) or compression or filter_method or interlace or
            (kind, depth) not in ((3, 4), (3, 8), (6, 8))):
        raise ValueError('Unexpected format for a Minecraft 1.21.11 tool sprite')
    pixel_stride = 4 if kind == 6 else 1
    row_size = (width * depth * pixel_stride + 7) // 8
    raw = zlib.decompress(b''.join(data for tag, data in chunks if tag == b'IDAT'))
    if len(raw) != height * (row_size + 1):
        raise ValueError('Unexpected tool sprite row count')
    previous = bytearray(row_size)
    rows = []
    for row in range(height):
        start = row * (row_size + 1)
        mode, current = raw[start], bytearray(raw[start + 1:start + 1 + row_size])
        if mode > 4:
            raise ValueError('Unexpected PNG filter')
        for index in range(row_size):
            left = current[index - pixel_stride] if index >= pixel_stride else 0
            up = previous[index]
            corner = previous[index - pixel_stride] if index >= pixel_stride else 0
            predictions = (0, left, up, (left + up) // 2, _paeth(left, up, corner))
            current[index] = (current[index] + predictions[mode]) & 255
        previous = current
        if kind == 6:
            rows.append(tuple(current[3::4]))
            continue
        indices = current if depth == 8 else (nibble for value in current for nibble in (value >> 4, value & 15))
        palette_alpha = values.get(b'tRNS', b'')
        rows.append(tuple(palette_alpha[index] if index < len(palette_alpha) else 255 for index in indices))
    return rows


def _png(width, height, rgba):
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))

    header = struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)
    stride = width * 4
    scanlines = b''.join(b'\0' + rgba[start:start + stride] for start in range(0, len(rgba), stride))
    return PNG_HEADER + chunk(b'IHDR', header) + chunk(b'IDAT', zlib.compress(scanlines, 9)) + chunk(b'IEND', b'')


def _outline_textures(occupied):
    """Grow the silhouette by one and two item pixels, with the source area always transparent."""
    reach = PADDING * MASK_SCALE
    near = (MASK_SCALE * 2) ** 2
    far = (reach * 2) ** 2
    distance = [far + 1] * (MASK_SIZE * MASK_SIZE)
    for x, y in occupied:
        left, top = (x + PADDING) * MASK_SCALE, (y + PADDING) * MASK_SCALE
        right, bottom = left + MASK_SCALE, top + MASK_SCALE
        for sy in range(top - reach, bottom + reach):
            dy = max(top * 2 - (sy * 2 + 1), 0, (sy * 2 + 1) - bottom * 2)
            for sx in range(left - reach, right + reach):
                dx = max(left * 2 - (sx * 2 + 1), 0, (sx * 2 + 1) - right * 2)
                index = sy * MASK_SIZE + sx
                distance[index] = min(distance[index], dx * dx + dy * dy)

    for radius in (near, far):
        pixels = bytearray()
        for squared in distance:
            brightness = 255 if squared <= near else 168
            pixels += bytes((brightness, brightness, brightness, 255 if 0 < squared <= radius else 0))
        yield _png(MASK_SIZE, MASK_SIZE, pixels)


def _face(texture, uv):
    return {'texture': texture, 'uv': uv, 'tintindex': 0}


def _panel(texture, low, high, light):
    return {
        'from': [low, low, 7.5], 'to': [high, high, 8.5], 'shade': False, 'light_emission': light,
        'faces': {'south': _face(texture, [0, 0, 16, 16]), 'north': _face(texture, [16, 0, 0, 16])},
    }


def _lit_body(name, occupied):
    # Preserve the vanilla sprite faces and add its one-pixel-deep exposed walls.
    elements = [_panel('#body', 0, 16, 15)]
    for x, y in sorted(occupied):
        bottom, top = ITEM_PIXELS - y - 1, ITEM_PIXELS - y
        u, v = x + .5, y + .5
        for dx, dy, face in ((-1, 0, 'west'), (1, 0, 'east'), (0, -1, 'up'), (0, 1, 'down')):
            if (x + dx, y + dy) in occupied:
                continue
            left, right = (x + (dx > 0),) * 2 if dx else (x, x + 1)
            low, high = (bottom + (dy < 0),) * 2 if dy else (bottom, top)
            elements.append({
                'from': [left, low, 7.5], 'to': [right, high, 8.5], 'shade': False, 'light_emission': 15,
                'faces': {face: _face('#body', [u - .125, v - .125, u + .125, v + .125])},
            })
    return {'parent': f'minecraft:item/{name}', 'textures': {'body': f'minecraft:item/{name}'}, 'elements': elements}


def hand_finish_pack(pack_type, client_jar):
    """Build the portable template using the installed vanilla client sprites as mask input."""
    pack = pack_type(HAND_FINISH_PACK, [75, 0], 'RIMVISUALS · Hand Color, Hand Glow · held tools')
    with ZipFile(client_jar) as vanilla:
        if json.loads(vanilla.read('version.json'))['id'] != '1.21.11':
            raise ValueError('Hand Finish requires a vanilla Java 1.21.11 client JAR')
        for name in TOOLS:
            original = json.loads(vanilla.read(f'{ITEMS}/{name}.json'))
            if original != {'model': _stock_item(name)}:
                raise ValueError(f'Unexpected vanilla item definition for {name}')
            pixels = _sprite_alpha(vanilla.read(f'assets/minecraft/textures/item/{name}.png'))
            occupied = {(x, y) for y, row in enumerate(pixels) for x, alpha in enumerate(row) if alpha >= 26}
            pack.json(f'{ITEMS}/{name}.json', _item_definition(name, HAND_FINISH_DEFAULTS))
            pack.json(f'{MODELS}/lit/{name}.json', _lit_body(name, occupied))
            for width, image in enumerate(_outline_textures(occupied), 1):
                pack.entries[f'{TEXTURES}/contour_{width}/{name}.png'] = image
                pack.json(f'{MODELS}/contour_{width}/{name}.json', {
                    'parent': f'minecraft:item/{name}',
                    'textures': {'mask': f'{MODEL_ID}/contour_{width}/{name}'},
                    'elements': [_panel('#mask', -PADDING, ITEM_PIXELS + PADDING, 15)],
                })
    return pack
