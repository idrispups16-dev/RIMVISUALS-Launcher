"""Optional vanilla data pack for water-specific fog in Java 1.21.11."""


WATER_FOG_PACK_FILENAME = "RIMVISUALS-Water-Fog-1.21.11.zip"
WATER_FOG_ATTRIBUTE = "minecraft:visual/water_fog_color"
WATER_FOG_TIMELINE = "rimvisuals:water_fog"
WATER_FOG_TINT = "#b3287e8b"


def water_fog_pack(pack_type):
    pack = pack_type(WATER_FOG_PACK_FILENAME, [94, 1], "RIMVISUALS · Water Color · подводная дымка")
    # All vanilla dimension timelines include this tag. Append one track without
    # replacing the biome or dimension definitions supplied by the world.
    pack.json("data/minecraft/tags/timeline/universal.json", {
        "replace": False, "values": [WATER_FOG_TIMELINE],
    })
    pack.json("data/rimvisuals/timeline/water_fog.json", {
        "tracks": {WATER_FOG_ATTRIBUTE: {
            "ease": "constant", "modifier": "alpha_blend",
            "keyframes": [{"ticks": 0, "value": WATER_FOG_TINT}],
        }},
    })
    return pack
