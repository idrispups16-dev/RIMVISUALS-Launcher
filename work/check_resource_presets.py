"""Check that editable presets produce usable archives and change only intended assets."""

from base64 import b64decode
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
from pathlib import Path
import struct
from subprocess import run
import sys
import unittest
from zipfile import ZipFile
import zlib


SCRIPT = Path('outputs/RIMVISUALS-Interface/resource-presets.py')
sys.path.insert(0, str(SCRIPT.resolve().parent))
spec = spec_from_file_location('resource_presets', SCRIPT)
preset = module_from_spec(spec)
spec.loader.exec_module(preset)


def archive_files(raw):
    with ZipFile(BytesIO(raw)) as archive:
        assert archive.testzip() is None
        return {name: archive.read(name) for name in archive.namelist()}


def baseline(id):
    with ZipFile(preset.TEMPLATES) as archive:
        return archive_files(archive.read(f'RIMVISUALS-{preset.TITLES[id]}-1.21.11.zip'))


def png_rows(raw):
    width, height = struct.unpack('>II', raw[16:24])
    chunks = bytearray()
    cursor = 8
    while cursor < len(raw):
        size, kind = struct.unpack_from('>I4s',raw,cursor)
        if kind == b'IDAT':
            chunks.extend(raw[cursor + 8:cursor + 8 + size])
        cursor += size + 12
    return (width, height), zlib.decompress(chunks)


class ResourcePresetTests(unittest.TestCase):
    def test_defaults_package_the_same_asset_set(self):
        self.assertEqual(len(preset.TITLES), 15)
        for id in preset.TITLES:
            with self.subTest(preset=id):
                name, raw = preset.build(id,{})
                files = archive_files(raw)
                self.assertTrue(name.endswith('-Custom-1.21.11.zip'))
                self.assertEqual(files.keys(), baseline(id).keys())
                meta = json.loads(files['pack.mcmeta'])['pack']
                expected = [94,1] if id == 'water-fog' else [75,0]
                self.assertEqual(meta['min_format'], expected)
                self.assertEqual(meta['max_format'], expected)

    def test_water_fog_is_one_world_attribute_in_a_datapack(self):
        request = {'preset':'water-fog','options':{'color':'#2189ac','opacity':60}}
        result = run([sys.executable, str(SCRIPT), json.dumps(request)], capture_output=True, check=True, text=True)
        payload = json.loads(result.stdout)
        self.assertEqual(payload['kind'], 'datapack')
        files = archive_files(b64decode(payload['zip'], validate=True))
        self.assertEqual(set(files), {'pack.mcmeta', preset.WATER_TIMELINE, 'data/minecraft/tags/timeline/universal.json'})
        tracks = json.loads(files[preset.WATER_TIMELINE])['tracks']
        self.assertEqual(set(tracks), {preset.WATER_ATTRIBUTE})
        self.assertEqual(tracks[preset.WATER_ATTRIBUTE]['modifier'], 'alpha_blend')
        self.assertEqual(tracks[preset.WATER_ATTRIBUTE]['keyframes'], [{'ticks':0,'value':'#992189ac'}])

    def test_hand_lighting_selects_actual_main_and_offhand_in_first_person(self):
        _, raw = preset.build('hand-lighting',{'main':True,'off':False,'level':12})
        files = archive_files(raw)
        plane = 'assets/rimvisuals/models/item/hand_light/plane.json'
        self.assertEqual(json.loads(files[plane])['elements'][0]['light_emission'],12)
        models = [name for name in files if name.startswith('assets/minecraft/items/')]
        self.assertEqual(len(models),35)
        for name in models:
            item = Path(name).stem
            model = json.loads(files[name])['model']
            self.assertEqual(model['property'],'minecraft:display_context')
            self.assertEqual(model['fallback']['model'],f'minecraft:item/{item}')
            for hand in model['cases']:
                side = 'left' if hand['when'] == 'firstperson_lefthand' else 'right'
                self.assertEqual(hand['model']['property'],'minecraft:main_hand')
                self.assertEqual(hand['model']['fallback'],model['fallback'])
                self.assertEqual(hand['model']['cases'],[{'when':side,'model':{'type':'minecraft:model','model':f'rimvisuals:item/hand_light/{item}'}}])
            reference = json.loads(files[f'assets/rimvisuals/models/item/hand_light/{item}.json'])
            self.assertEqual(reference['textures']['layer0'],f'minecraft:item/{item}')
        self.assertTrue(all(not name.endswith('.png') for name in files))
        with self.assertRaises(ValueError):
            preset.build('hand-lighting',{'main':1})

    def test_editable_shader_constants_and_input_validation(self):
        result = run([sys.executable, str(SCRIPT), json.dumps({'preset':'atmosphere','options':{
            'skyColor':'#804020','skyStrength':21,'fogColor':'#4090ff','fogStart':32,'fogEnd':96,
        }})], capture_output=True, check=True, text=True)
        files = archive_files(b64decode(json.loads(result.stdout)['zip'], validate=True))
        self.assertIn(b'vec3(0.501961, 0.250980, 0.125490)', files[preset.SKY])
        self.assertIn(b'const float strength = 0.2100;', files[preset.SKY])
        self.assertIn(b'vec3(0.250980, 0.564706, 1.000000)', files[preset.FOG])
        self.assertIn(b'presetStart = 32.000;', files[preset.FOG])
        self.assertEqual(files[preset.FOG].count(b'presetEnd = 96.000;'), 2)
        hit = archive_files(preset.build('hit-color',{'color':'#00ff66'})[1])[preset.HIT]
        self.assertIn(b'vec3(0.000000, 1.000000, 0.400000)',hit)
        self.assertIn(b'178.0 / 255.0',hit)
        cases = (
            ('fog', {'fogStart':128, 'fogEnd':128}), ('fog', {'fogEnd':True}),
            ('sky', {'skyColor':'#zzzzzz'}), ('viewmodel', {'leftZ':float('nan')}),
            ('hit-color', {'path':'other'}), ('../outside', {}),
        )
        for id, options in cases:
            with self.subTest(preset=id, options=options), self.assertRaises(ValueError):
                preset.build(id,options)

    def test_textures_preserve_animation_frame_layout_and_opacity(self):
        cases = {
            'weather': {'rainColor':'#ff8877', 'snowColor':'#99ffdd'},
            'water':{'color':'#ff99ff'}, 'lava':{'color':'#33bbff'},
            'biomes':{'grassColor':'#99aa55','foliageColor':'#77aabb','dryColor':'#eeaa66'},
        }
        for id,options in cases.items():
            old = baseline(id)
            new = archive_files(preset.build(id,options)[1])
            for name,data in new.items():
                if name.endswith('.png'):
                    with self.subTest(texture=name):
                        size, pixels = png_rows(data)
                        old_size, old_pixels = png_rows(old[name])
                        self.assertEqual(size, old_size)
                        self.assertNotEqual(pixels, old_pixels)
                        width,height = size
                        stride = width * 4 + 1
                        for row in range(height):
                            start = row * stride + 4
                            self.assertEqual(pixels[start:(row + 1) * stride:4], old_pixels[start:(row + 1) * stride:4])
                elif name.endswith('.png.mcmeta'):
                    self.assertEqual(data,old[name])

    def test_display_controls_change_only_the_requested_slots(self):
        old = baseline('viewmodel')
        custom = archive_files(preset.build('viewmodel',{'rightX':-1.5,'leftZ':2,'scale':120,'leftScale':75,'rightScale':130})[1])
        tested = 0
        for name,data in old.items():
            if not name.endswith('.json'):
                continue
            original = json.loads(data).get('display', {})
            configured = json.loads(custom[name]).get('display', {})
            right = 'firstperson_righthand'
            left = 'firstperson_lefthand'
            if not {right,left} <= original.keys():
                self.assertEqual(data,custom[name])
                continue
            tested += 1
            self.assertEqual(configured[right]['translation'][0], round(original[right]['translation'][0] - 1.5,4))
            self.assertEqual(configured[left]['translation'][2], round(original[left]['translation'][2] + 2,4))
            self.assertEqual(configured[left]['scale'][0], round(original[left]['scale'][0] * .9,4))
            self.assertEqual(configured[right]['scale'][0], round(original[right]['scale'][0] * 1.56,4))
            self.assertEqual({slot for slot in original if original[slot] != configured[slot]}, {right,left})
        self.assertGreaterEqual(tested, 15)
        model = f'{preset.ASSETS}models/item/generated.json'
        original = json.loads(baseline('flat-drops')[model])['display']
        configured = json.loads(archive_files(preset.build('flat-drops',{'angle':86})[1])[model])['display']
        self.assertEqual(configured['ground']['rotation'][0],86)
        self.assertEqual({slot for slot in original if original[slot] != configured[slot]}, {'ground'})


if __name__ == '__main__':
    unittest.main()
