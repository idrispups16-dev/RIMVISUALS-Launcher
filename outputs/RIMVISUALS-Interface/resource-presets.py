"""Build a Minecraft 1.21.11 resource pack from the bundled RIMVISUALS templates."""

from base64 import b64encode
from io import BytesIO
import json
import math
from pathlib import Path
import re
import struct
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import zlib

from vanilla_fx_hand_finish import HAND_FINISH_FIELDS, configure_hand_finish


TEMPLATES = Path(__file__).with_name('resource-preset-templates.zip')
ASSETS = 'assets/minecraft/'
PNG_HEADER = b'\x89PNG\r\n\x1a\n'
TITLES = {
    'hit-color': 'Hit-Color', 'sky': 'Custom-Sky', 'fog': 'Custom-Fog', 'atmosphere': 'Atmosphere',
    'weather': 'Weather-Color', 'water': 'Water-Color', 'lava': 'Lava-Color', 'biomes': 'Biome-Colors',
    'viewmodel': 'Viewmodel', 'flat-drops': 'Flat-Drops', 'fullbright': 'Fullbright',
    'night-vision': 'Steady-Night-Vision',
    'water-fog': 'Water-Fog',
    'hand-lighting': 'Hand-Lighting',
    'hand-finish': 'Hand-Finish',
}
SKY = f'{ASSETS}shaders/core/sky.fsh'
FOG = f'{ASSETS}shaders/include/fog.glsl'
HIT = f'{ASSETS}shaders/core/entity.fsh'
WATER_TIMELINE = 'data/rimvisuals/timeline/water_fog.json'
WATER_ATTRIBUTE = 'minecraft:visual/water_fog_color'
FIELDS = {
    'hit-color': {'color'}, 'sky': {'skyColor', 'skyStrength'}, 'fog': {'fogColor', 'fogStart', 'fogEnd'},
    'atmosphere': {'skyColor', 'skyStrength', 'fogColor', 'fogStart', 'fogEnd'},
    'weather': {'rainColor', 'snowColor'}, 'water': {'color'}, 'lava': {'color'},
    'biomes': {'grassColor', 'foliageColor', 'dryColor'},
    'viewmodel': {f'{hand}{axis}' for hand in ('left', 'right') for axis in ('X', 'Y', 'Z', 'Scale')} | {'scale'},
    'flat-drops': {'angle'}, 'fullbright': set(), 'night-vision': set(), 'water-fog': {'color', 'opacity'},
    'hand-lighting': {'main', 'off', 'level'},
    'hand-finish': HAND_FINISH_FIELDS,
}


def channels(color):
    if type(color) is not str or not re.fullmatch(r'#[\da-fA-F]{6}', color, flags=re.ASCII):
        raise ValueError('Invalid color')
    return tuple(int(color[pos:pos + 2], 16) for pos in (1, 3, 5))


def number(options, name, default, minimum, maximum):
    value = options.get(name, default)
    if type(value) not in (int, float) or not minimum <= value <= maximum or not math.isfinite(value):
        raise ValueError(f'Invalid value for {name}')
    return value


def glsl_rgb(color):
    return 'vec3(' + ', '.join(f'{channel / 255:.6f}' for channel in channels(color)) + ')'


def replace(entries, name, token, value, count=1):
    source = entries[name].decode('utf-8')
    if source.count(token) != count:
        raise ValueError(f'Unexpected resource template for {name}')
    entries[name] = source.replace(token, value).encode('utf-8')


def shade(entries, options):
    if HIT in entries and 'color' in options:
        replace(entries, HIT, 'vec3(0.71, 0.43, 0.95)', glsl_rgb(options['color']))
    if SKY in entries:
        if 'skyColor' in options:
            replace(entries, SKY, 'vec3(0.62, 0.54, 0.95)', glsl_rgb(options['skyColor']))
        strength = number(options, 'skyStrength', 60, 0, 100)
        replace(entries, SKY, 'const float strength = 0.60;', f'const float strength = {strength / 100:.4f};')
    if FOG in entries:
        if 'fogColor' in options:
            replace(entries, FOG, 'vec3(0.55, 0.63, 0.81)', glsl_rgb(options['fogColor']))
        start = number(options, 'fogStart', 64, 8, 192)
        end = number(options, 'fogEnd', 128, 16, 256)
        if start + 8 > end:
            raise ValueError('The fog range needs at least eight blocks')
        replace(entries, FOG, 'presetStart = 64.0;', f'presetStart = {start:.3f};')
        replace(entries, FOG, 'presetEnd = 128.0;', f'presetEnd = {end:.3f};', count=2)


def png_chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))


def tint_png(image, color):
    # The renderer ships its own 8-bit RGBA images with unfiltered rows.
    header = image[16:29]
    width, height, depth, color_type, compression, filter_type, interlace = struct.unpack('>IIBBBBB', header)
    if image[:8] != PNG_HEADER or (depth, color_type, compression, filter_type, interlace) != (8, 6, 0, 0, 0):
        raise ValueError('Unexpected texture template')
    compressed = bytearray()
    offset = 8
    while offset + 12 <= len(image):
        size, kind = struct.unpack_from('>I4s', image, offset)
        if kind == b'IDAT':
            compressed.extend(image[offset + 8:offset + 8 + size])
        offset += size + 12
    rows = bytearray(zlib.decompress(compressed))
    stride = width * 4 + 1
    if len(rows) != stride * height or any(rows[::stride]):
        raise ValueError('Unexpected texture rows')
    peak = max(max(rows[index:index + 3]) for row in range(height)
               for index in range(row * stride + 1, (row + 1) * stride, 4)) or 1
    for row in range(height):
        for index in range(row * stride + 1, (row + 1) * stride, 4):
            level = max(rows[index:index + 3]) / peak
            rows[index:index + 3] = bytes(round(channel * level) for channel in color)
    return PNG_HEADER + png_chunk(b'IHDR', header) + png_chunk(b'IDAT', zlib.compress(rows, 9)) + png_chunk(b'IEND', b'')


def tint_textures(entries, preset, options):
    if preset in ('water', 'lava'):
        if 'color' in options:
            for name in entries:
                if name.startswith(f'{ASSETS}textures/block/{preset}_') and name.endswith('.png'):
                    entries[name] = tint_png(entries[name], channels(options['color']))
        return
    paths = {
        'weather': {'rainColor': 'environment/rain', 'snowColor': 'environment/snow'},
        'biomes': {'grassColor': 'colormap/grass', 'foliageColor': 'colormap/foliage', 'dryColor': 'colormap/dry_foliage'},
    }
    for field, filename in paths.get(preset, {}).items():
        if field in options:
            name = f'{ASSETS}textures/{filename}.png'
            entries[name] = tint_png(entries[name], channels(options[field]))


def set_item_transforms(entries, preset, options):
    if preset == 'viewmodel':
        offset = {hand: [number(options, f'{hand}{axis}', 0, -6, 6) for axis in 'XYZ']
                  for hand in ('left', 'right')}
        scale = number(options, 'scale', 100, 50, 160) / 100
        side_scale = {hand: scale * number(options, f'{hand}Scale', 100, 50, 160) / 100 for hand in offset}
        for path, data in entries.items():
            if not path.endswith('.json') or not path.startswith((f'{ASSETS}models/item/', 'assets/rimvisuals/models/item/')):
                continue
            model = json.loads(data)
            renders = model.get('display', {})
            poses = {hand: renders.get(f'firstperson_{hand}hand') for hand in offset}
            if not all(poses.values()):
                continue
            for hand, vector in offset.items():
                display = poses[hand]
                display['translation'] = [round(base + delta, 4) for base, delta in zip(display['translation'], vector)]
                display['scale'] = [round(base * side_scale[hand], 4) for base in display['scale']]
            entries[path] = json.dumps(model, indent=2).encode('utf-8')
    if preset == 'flat-drops':
        path = f'{ASSETS}models/item/generated.json'
        model = json.loads(entries[path])
        model['display']['ground']['rotation'][0] = number(options, 'angle', 70, 0, 90)
        entries[path] = json.dumps(model, indent=2).encode('utf-8')


def tint_underwater(entries, options):
    timeline = json.loads(entries[WATER_TIMELINE])
    frame = timeline['tracks'][WATER_ATTRIBUTE]['keyframes'][0]
    original = frame['value']
    opacity = number(options, 'opacity', 70, 0, 100)
    alpha = round(opacity * 255 / 100) if 'opacity' in options else int(original[1:3], 16)
    red, green, blue = channels(options.get('color', '#' + original[3:]))
    frame['value'] = f'#{alpha:02x}{red:02x}{green:02x}{blue:02x}'
    entries[WATER_TIMELINE] = json.dumps(timeline, indent=2).encode('utf-8')


def set_hand_lighting(entries, options):
    main, off = options.get('main', True), options.get('off', True)
    level = number(options, 'level', 15, 0, 15)
    if type(main) is not bool or type(off) is not bool or type(level) is not int:
        raise ValueError('Invalid hand lighting settings')
    plane = 'assets/rimvisuals/models/item/hand_light/plane.json'
    body = json.loads(entries[plane])
    body['elements'][0]['light_emission'] = level
    entries[plane] = json.dumps(body, indent=2).encode('utf-8')
    for path, data in entries.items():
        if not path.startswith(f'{ASSETS}items/'):
            continue
        item = json.loads(data)
        selection = item['model']
        for hand in selection['cases']:
            side = 'left' if hand['when'] == 'firstperson_lefthand' else 'right'
            matches = hand['model']['cases']
            hand['model']['cases'] = [
                choice for choice in matches if (main if choice['when'] == side else off)
            ]
            if not hand['model']['cases']:
                hand['model'] = hand['model']['fallback']
        entries[path] = json.dumps(item, indent=2).encode('utf-8')


def build(preset, options, templates=TEMPLATES):
    if type(preset) is not str or preset not in TITLES or type(options) is not dict or options.keys() - FIELDS[preset]:
        raise ValueError('Unknown resource preset or setting')
    title = TITLES[preset]
    with ZipFile(templates) as bundle:
        original = bundle.read(f'RIMVISUALS-{title}-1.21.11.zip')
    with ZipFile(BytesIO(original)) as source:
        entries = {name: source.read(name) for name in source.namelist()}
    shade(entries, options)
    tint_textures(entries, preset, options)
    set_item_transforms(entries, preset, options)
    if preset == 'water-fog':
        tint_underwater(entries, options)
    if preset == 'hand-lighting':
        set_hand_lighting(entries, options)
    if preset == 'hand-finish':
        configure_hand_finish(entries, options)
    meta = json.loads(entries['pack.mcmeta'])
    meta['pack']['description'] = f'RIMVISUALS · {title}'
    entries['pack.mcmeta'] = json.dumps(meta, ensure_ascii=False).encode('utf-8')
    target = BytesIO()
    with ZipFile(target, 'w') as archive:
        for name, data in sorted(entries.items()):
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    return f'RIMVISUALS-{title}-Custom-1.21.11.zip', target.getvalue()


def main():
    try:
        request = json.loads(sys.argv[1])
        filename, raw = build(request['preset'], request['options'])
    except (IndexError, KeyError, TypeError, ValueError, OSError, OverflowError, zlib.error) as error:
        print(error, file=sys.stderr)
        return 1
    kind = 'datapack' if request['preset'] == 'water-fog' else 'resourcepack'
    print(json.dumps({'filename': filename, 'kind': kind, 'zip': b64encode(raw).decode('ascii')}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
