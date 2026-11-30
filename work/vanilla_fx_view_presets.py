"""Independent Minecraft Java 1.21.11 biome and item display presets."""

import json
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from vanilla_fx_materials import NAMESPACE, RANGE, rgba_png


# Climate colormap corners ordered warm/wet, warm/dry, cold.
CLIMATE_PALETTES = {
    "grass": ((79, 178, 125), (180, 146, 83), (97, 137, 130)),
    "foliage": ((59, 148, 98), (148, 130, 75), (82, 123, 119)),
    "dry_foliage": ((148, 118, 72), (196, 140, 78), (115, 122, 103)),
}

FLAT_VIEWMODEL_PARENT = "rimvisuals:item/viewmodel_flat"
FLAT_VIEWMODEL_ITEMS = (
    "apple", "baked_potato", "beetroot", "beetroot_soup", "bread", "carrot", "chorus_fruit",
    "cooked_beef", "cooked_chicken", "cooked_cod", "cooked_mutton", "cooked_porkchop", "cooked_rabbit",
    "cooked_salmon", "cookie", "dried_kelp", "enchanted_golden_apple", "glow_berries", "golden_apple",
    "golden_carrot", "honey_bottle", "melon_slice", "mushroom_stew", "pumpkin_pie", "rabbit_stew",
    "suspicious_stew", "sweet_berries", "bucket", "water_bucket", "lava_bucket", "milk_bucket",
    "powder_snow_bucket", "cod_bucket", "salmon_bucket", "pufferfish_bucket", "tropical_fish_bucket",
    "axolotl_bucket", "tadpole_bucket", "egg", "blue_egg", "brown_egg", "snowball", "ender_pearl",
    "wind_charge", "firework_rocket", "experience_bottle", "fire_charge", "glass_bottle",
    "flint_and_steel", "shears", "totem_of_undying", "potion", "splash_potion", "lingering_potion",
    "dragon_breath",
)


def biome_colormap(palette):
    size, max_index = 256, 255
    pixels = bytearray()
    for y in range(size):
        for x in range(size):
            # Vanilla multiplies rainfall by temperature. Its lookups stay in y >= x.
            dry_index = max(y, x)
            weights = (max_index - dry_index, dry_index - x, x)
            for channel in range(3):
                weighted = sum(color[channel] * weight for color, weight in zip(palette, weights))
                pixels.append((weighted + max_index // 2) // max_index)
            pixels.append(255)
    return rgba_png(size, size, pixels)


def transform(rotation, translation, scale):
    factors = scale if isinstance(scale, (list, tuple)) else [scale] * 3
    return {"rotation": rotation, "translation": translation, "scale": factors}


def hand_slots(context, right, left):
    return {f"{context}_righthand": transform(*right), f"{context}_lefthand": transform(*left)}


def handheld_model(parent, facing, third_depth, third_scale, first_position, first_scale):
    return {
        "parent": parent,
        "display": {
            "thirdperson_righthand": transform([0, facing, 55], [0, 4, third_depth], third_scale),
            "thirdperson_lefthand": transform([0, -facing, -55], [0, 4, third_depth], third_scale),
            "firstperson_righthand": transform([0, facing, 25], first_position, first_scale),
            "firstperson_lefthand": transform([0, -facing, -25], first_position, first_scale),
        },
    }


def bow_models():
    return {
        "bow": {
            "parent": "item/generated",
            "textures": {"layer0": "item/bow"},
            "display": {
                **hand_slots("thirdperson", ([-80, 260, -40], [-1, -2, 2.5], .9),
                             ([-80, -280, 40], [-1, -2, 2.5], .9)),
                **hand_slots("firstperson", ([0, -90, 25], [1.65, 1.8, 1.02], .60),
                             ([0, 90, -25], [1.65, 1.8, 1.02], .60)),
            },
        },
        "crossbow": {
            "parent": "item/generated",
            "textures": {"layer0": "item/crossbow_standby"},
            "display": {
                **hand_slots("thirdperson", ([-90, 0, -60], [2, .1, -3], .9),
                             ([-90, 0, 30], [2, .1, -3], .9)),
                **hand_slots("firstperson", ([-90, 0, -55], [1.2, 1.95, 1.05], .61),
                             ([-90, 0, 35], [1.2, 1.95, 1.05], .61)),
            },
        },
    }


def shield_models():
    particle = {"particle": "block/dark_oak_planks"}
    gui = transform([15, -25, -5], [2, 3, 0], .65)
    return {
        "shield": {
            "gui_light": "front",
            "textures": particle,
            "display": {
                **hand_slots("thirdperson", ([0, 90, 0], [10, 6, -4], 1),
                             ([0, 90, 0], [10, 6, 12], 1)),
                **hand_slots("firstperson", ([0, 180, 5], [-10.25, 1.3, -10], 1.11),
                             ([0, 180, 5], [10.25, -.7, -10], 1.11)),
                "gui": gui,
                "fixed": transform([0, 180, 0], [-4.5, 4.5, -5], .55),
                "on_shelf": transform([0, 0, 0], [11, 18.5, 8.7], 1.4),
                "ground": transform([0, 0, 0], [2, 4, 2], .25),
            },
        },
        "shield_blocking": {
            "gui_light": "front",
            "textures": particle,
            "display": {
                **hand_slots("thirdperson", ([45, 155, 0], [-3.49, 11, -2], 1),
                             ([45, 155, 0], [11.51, 7, 2.5], 1)),
                **hand_slots("firstperson", ([0, 180, -5], [-15, 4.3, -11], 1.11),
                             ([0, 180, -5], [5, 4.3, -11], 1.11)),
                "gui": gui,
            },
        },
    }


def trident_models():
    shared = {
        **hand_slots("firstperson", ([0, -90, 25], [-3, 15.9, .9], .9),
                     ([0, 90, -25], [13, 15.9, .9], .9)),
        "gui": transform([15, -25, -5], [2, 3, 0], .65),
        "fixed": transform([0, 180, 0], [-2, 4, -5], .5),
        "ground": transform([0, 0, 0], [4, 4, 2], .25),
    }
    held = hand_slots("thirdperson", ([0, 60, 0], [11, 17, -2], 1),
                      ([0, 60, 0], [3, 17, 12], 1))
    throwing = hand_slots("thirdperson", ([0, 90, 180], [8, -17, 9], 1),
                          ([0, 90, 180], [8, -17, -7], 1))
    return {name: {"gui_light": "front", "textures": {"particle": "item/trident"},
                   "display": {**thirdperson, **shared}}
            for name, thirdperson in (("trident_in_hand", held), ("trident_throwing", throwing))}


def brush_models(first_right):
    first = hand_slots("firstperson", first_right, ([55, -85, 0], [8, -.4, -5.2], .9))
    return {
        name: {"parent": "item/generated", "textures": {"layer0": "item/brush"}, "display": {
            **first,
            **hand_slots("thirdperson", ([0, 0, angle], [x, y, 0], .9),
                         ([0, 0, -angle], [-x, y, 0], .9)),
        }}
        for name, angle, x, y in (
            ("brush", 45, 0, 4), ("brush_brushing_0", 0, 4, 2),
            ("brush_brushing_1", 45, 0, 4), ("brush_brushing_2", 90, -4, 2),
        )
    }


def viewmodel_models():
    # This intermediary keeps the stock generated model and its ground display
    # available to every curated sprite, including when Flat Drops is enabled.
    flat_right = ([0, -90, 25], [1.63, 1.65, 1.13], .59)
    flat_left = ([0, 90, -25], [1.63, 1.65, 1.13], .59)
    models = {
        "handheld": handheld_model("item/generated", -90, .5, .85, [1.9, 1.35, .9], .59),
        "handheld_rod": handheld_model("item/handheld", 90, 2.5, .85, [1, .55, .62], .59),
        "handheld_mace": handheld_model("item/handheld", -90, 1, 1, [1.1, 1.65, .68], .79),
        **bow_models(),
        **shield_models(),
        **trident_models(),
        **brush_models(flat_right),
        "spear_in_hand": {
            "gui_light": "front",
            "parent": "item/generated",
            "display": {
                **hand_slots("firstperson", ([-20, 90, -35], [3.3, 1.2, .2], [1.19, 1.19, .595]),
                             ([-20, -90, 35], [3.3, 1.2, .2], [1.19, 1.19, .595])),
                **hand_slots("thirdperson", ([5, 270, -40], [0, 2, 2], [1.7, 1.7, .85]),
                             ([5, -270, 40], [0, 2, 2], [1.7, 1.7, .85])),
            },
        },
    }
    for name in FLAT_VIEWMODEL_ITEMS:
        sprite = "golden_apple" if name == "enchanted_golden_apple" else name
        textures = {"layer0": f"minecraft:item/{sprite}"}
        if name in ("potion", "splash_potion", "lingering_potion"):
            textures = {"layer0": "minecraft:item/potion_overlay", "layer1": f"minecraft:item/{name}"}
        models[name] = {"parent": FLAT_VIEWMODEL_PARENT, "textures": textures}
    entries = {model_resource(name): pack_json(model) for name, model in models.items()}
    entries["assets/rimvisuals/models/item/viewmodel_flat.json"] = pack_json({
        "parent": "minecraft:item/generated",
        "display": hand_slots("firstperson", flat_right, flat_left),
    })
    return entries


def flat_drop_model():
    # Other slots and front GUI lighting match the 1.21.11 generated model.
    return {
        "parent": "builtin/generated",
        "gui_light": "front",
        "display": {
            "ground": transform([70, 0, 0], [0, 2, 0], .5),
            "head": transform([0, 180, 0], [0, 13, 7], 1),
            "thirdperson_righthand": transform([0, 0, 0], [0, 3, 1], .55),
            "firstperson_righthand": transform([0, -90, 25], [1.13, 3.2, 1.13], .68),
            "fixed": {"rotation": [0, 180, 0], "scale": [1, 1, 1]},
        },
    }


def model_resource(name):
    return f"{NAMESPACE}/models/item/{name}.json"


def pack_json(value):
    return json.dumps(value, indent=2) + "\n"


def build_view_preset_packs(destination):
    """Write the three version-specific packs and return the paths by module ID."""
    biome = {f"{NAMESPACE}/textures/colormap/{name}.png": biome_colormap(palette)
             for name, palette in CLIMATE_PALETTES.items()}
    packs = (
        ("biome-colors", "Biome-Colors", "Cool meadow and woodland color maps", biome),
        ("viewmodel", "Viewmodel", "Compact first-person item models", viewmodel_models()),
        ("item-physics", "Flat-Drops", "Flatter ground display for generated items",
         {model_resource("generated"): pack_json(flat_drop_model())}),
    )
    destination.mkdir(parents=True, exist_ok=True)
    paths = {}
    for module, title, description, entries in packs:
        path = destination / f"RIMVISUALS-{title}-1.21.11.zip"
        meta = pack_json({"pack": {"description": f"RIMVISUALS · {description}", "min_format": RANGE, "max_format": RANGE}})
        with ZipFile(path, "w") as archive:
            for name, data in sorted({"pack.mcmeta": meta, **entries}.items()):
                archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
        paths[module] = path
    return paths
