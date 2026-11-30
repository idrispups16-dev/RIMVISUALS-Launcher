"""Optional renderer presets for the stock Java 1.21.11 resource-pack pipeline."""


RESOURCE_FORMAT = [75, 0]
SHADERS = 'assets/minecraft/shaders'

# The renderer uploads this std140 layout for the 16 by 16 lightmap pass.
LIGHTMAP_INTERFACE = """#version 330

layout(std140) uniform LightmapInfo {
    float AmbientLightFactor;
    float SkyFactor;
    float BlockFactor;
    float NightVisionFactor;
    float DarknessScale;
    float DarkenWorldFactor;
    float BrightnessFactor;
    vec3 SkyLightColor;
    vec3 AmbientColor;
} lightmapInfo;

in vec2 texCoord;
out vec4 fragColor;
"""

FULLBRIGHT = LIGHTMAP_INTERFACE + """
void main() {
    // White lightmap entries at every sky/block level, with the Darkness effect still active.
    float darkness = lightmapInfo.AmbientLightFactor == 0.0 ? lightmapInfo.DarknessScale : 0.0;
    fragColor = vec4(vec3(clamp(1.0 - darkness, 0.0, 1.0)), 1.0);
}
"""

STEADY_NIGHT_VISION = LIGHTMAP_INTERFACE + """
float lightCurve(float level) {
    return level / (4.0 - level * 3.0);
}

float brightest(vec3 color) {
    return max(color.r, max(color.g, color.b));
}

vec3 brightened(vec3 color) {
    float peak = brightest(color);
    if (peak <= 0.0) {
        return color;
    }
    float inverse = 1.0 - peak;
    float inverseSquared = inverse * inverse;
    return color * ((1.0 - inverseSquared * inverseSquared) / peak);
}

void main() {
    vec2 level = floor(16.0 * texCoord) / 15.0;
    float block = lightCurve(level.x) * lightmapInfo.BlockFactor;
    float sky = lightCurve(level.y) * lightmapInfo.SkyFactor;
    vec3 blockColor = block * vec3(1.0, 0.64 + 0.36 * block, 0.4 + 0.6 * block * block);
    vec3 lit = mix(blockColor, lightmapInfo.AmbientColor, lightmapInfo.AmbientLightFactor);
    lit = 0.96 * (lit + sky * lightmapInfo.SkyLightColor) + vec3(0.03);

    bool allowDarkness = lightmapInfo.AmbientLightFactor == 0.0;
    if (allowDarkness) {
        lit *= vec3(1.0) - lightmapInfo.DarkenWorldFactor * vec3(0.3, 0.4, 0.4);
    }

    // The duration is unavailable here. Use the positive factor as a presence signal.
    float peak = brightest(lit);
    if (lightmapInfo.NightVisionFactor > 0.0 && peak > 0.0 && peak < 1.0) {
        lit /= peak;
    }
    if (allowDarkness) {
        lit -= vec3(lightmapInfo.DarknessScale);
    }

    vec3 limited = clamp(lit, 0.0, 1.0);
    vec3 exposed = mix(limited, brightened(limited), lightmapInfo.BrightnessFactor);
    fragColor = vec4(exposed * 0.96 + vec3(0.03), 1.0);
}
"""

CUSTOM_SKY = """#version 330

#moj_import <minecraft:fog.glsl>
#moj_import <minecraft:dynamictransforms.glsl>

in float sphericalVertexDistance;
in float cylindricalVertexDistance;
out vec4 fragColor;

void main() {
    const vec3 palette = vec3(0.62, 0.54, 0.95);
    const float strength = 0.60;
    vec4 dome = ColorModulator;
    // Retain the changing sky brightness. A black horizon disc stays black here.
    float value = max(dome.r, max(dome.g, dome.b));
    dome.rgb = mix(dome.rgb, value * palette, strength);
    fragColor = apply_fog(dome, sphericalVertexDistance, cylindricalVertexDistance,
                          0.0, FogSkyEnd, FogSkyEnd, FogSkyEnd, FogColor);
}
"""

CUSTOM_FOG = """#version 330

layout(std140) uniform Fog {
    vec4 FogColor;
    float FogEnvironmentalStart;
    float FogEnvironmentalEnd;
    float FogRenderDistanceStart;
    float FogRenderDistanceEnd;
    float FogSkyEnd;
    float FogCloudsEnd;
};

float linear_fog_value(float distanceFromView, float start, float end) {
    if (distanceFromView <= start) {
        return 0.0;
    }
    return distanceFromView >= end ? 1.0 : (distanceFromView - start) / (end - start);
}

bool useDistancePreset(float envStart, float envEnd, float rangeStart, float rangeEnd) {
    const float presetEnd = 128.0;
    // Specialized sky, cloud and unfogged passes keep their original intervals.
    // Keep short environmental fog in control around fluids and visibility effects.
    return FogColor.a > 0.0 && rangeEnd > rangeStart && rangeEnd > 0.0
        && envStart == FogEnvironmentalStart && envEnd == FogEnvironmentalEnd
        && rangeStart == FogRenderDistanceStart && rangeEnd == FogRenderDistanceEnd
        && envEnd > min(rangeEnd, presetEnd);
}

float rimDistanceFog(float distanceFromView, float start, float end, bool preset) {
    const float presetStart = 64.0;
    const float presetEnd = 128.0;
    return preset ? linear_fog_value(distanceFromView, min(start, presetStart), min(end, presetEnd))
                  : linear_fog_value(distanceFromView, start, end);
}

float total_fog_value(float spherical, float cylindrical,
                      float envStart, float envEnd, float rangeStart, float rangeEnd) {
    bool preset = useDistancePreset(envStart, envEnd, rangeStart, rangeEnd);
    float environment = linear_fog_value(spherical, envStart, envEnd);
    return max(environment, rimDistanceFog(cylindrical, rangeStart, rangeEnd, preset));
}

vec4 apply_fog(vec4 source, float spherical, float cylindrical,
               float envStart, float envEnd, float rangeStart, float rangeEnd, vec4 fogColor) {
    const vec3 haze = vec3(0.55, 0.63, 0.81);
    bool preset = useDistancePreset(envStart, envEnd, rangeStart, rangeEnd);
    float environment = linear_fog_value(spherical, envStart, envEnd);
    float distanceFog = rimDistanceFog(cylindrical, rangeStart, rangeEnd, preset);
    // Tint the transition, returning to the vanilla color at the opaque horizon.
    float tint = preset ? 2.4 * distanceFog * (1.0 - distanceFog) * (1.0 - environment) : 0.0;
    vec3 target = mix(fogColor.rgb, haze, tint);
    return vec4(mix(source.rgb, target, max(environment, distanceFog) * fogColor.a), source.a);
}

float fog_spherical_distance(vec3 position) {
    return length(position);
}

float fog_cylindrical_distance(vec3 position) {
    return max(length(position.xz), abs(position.y));
}
"""


def lighting_packs(pack_type):
    """Yield individually selectable lighting presets and a combined sky/fog palette."""
    presets = (
        ('Fullbright', 'RIMVISUALS · Fullbright · яркая карта освещения', 'core/lightmap.fsh', FULLBRIGHT),
        ('Steady-Night-Vision', 'RIMVISUALS · ровное ночное зрение без мигания', 'core/lightmap.fsh', STEADY_NIGHT_VISION),
        ('Custom-Sky', 'RIMVISUALS · Custom Sky · сиреневый оттенок неба', 'core/sky.fsh', CUSTOM_SKY),
        ('Custom-Fog', 'RIMVISUALS · Custom Fog · ближняя холодная дымка', 'include/fog.glsl', CUSTOM_FOG),
    )
    for name, description, path, source in presets:
        pack = pack_type(f'RIMVISUALS-{name}-1.21.11.zip', RESOURCE_FORMAT, description)
        pack.entries[f'{SHADERS}/{path}'] = source
        yield pack
    atmosphere = pack_type('RIMVISUALS-Atmosphere-1.21.11.zip', RESOURCE_FORMAT, 'RIMVISUALS · сиреневое небо и холодная дымка')
    atmosphere.entries[f'{SHADERS}/core/sky.fsh'] = CUSTOM_SKY
    atmosphere.entries[f'{SHADERS}/include/fog.glsl'] = CUSTOM_FOG
    yield atmosphere
