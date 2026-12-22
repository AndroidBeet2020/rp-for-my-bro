#version 330
#extension GL_ARB_separate_shader_objects : require

#if !defined(IS_GUI) && !defined(IS_SEE_THROUGH)
#include <minecraft:fog.glsl>
#endif

#include <minecraft:dynamictransforms.glsl>
#include <minecraft:globals.glsl>
#include <minecraft:oit.glsl>

uniform sampler2D Sampler0;

#if !defined(IS_GUI) && !defined(IS_SEE_THROUGH)
layout(location = 0) in float sphericalVertexDistance;
layout(location = 1) in float cylindricalVertexDistance;
#endif

layout(location = 2) in vec4 vertexColor;
layout(location = 3) in vec2 texCoord0;

#ifndef OIT_ALPHA_ONLY
layout(location = 0) out vec4 fragColor;
#endif

vec4 calculateFinalColor(vec4 color) {
    #ifdef OIT_ACCUMULATE
    color = sampleColorForAccumulation(color);
    #endif

    #if !defined(IS_SEE_THROUGH) && !defined(IS_GUI)

    #ifdef OIT_ACCUMULATE
    vec4 fogColor = vec4(FogColor.rgb * color.a, FogColor.a);
    #else
    vec4 fogColor = FogColor;
    #endif

    color = apply_fog(color, sphericalVertexDistance, cylindricalVertexDistance, FogEnvironmentalStart, FogEnvironmentalEnd, FogRenderDistanceStart, FogRenderDistanceEnd, fogColor);
    #endif

    return color;
}

// StormRise menu animation, see tools/storm_text_shader.py
vec4 stormMenu(sampler2D atlas, vec2 uv, vec4 texel, float seconds) {
    int tag = int(texel.a * 255.0 + 0.5);
    if (tag != 5 && tag != 239 && tag != 243 && tag != 249 && tag != 250 && tag != 251 && tag != 253) return texel;
    ivec3 bits = ivec3(texel.rgb * 255.0 + 0.5);
    int data = (bits.r & 3) * 32 + (bits.g & 3) * 8 + (bits.b & 7);
    ivec2 cell = ivec2(floor(uv * vec2(textureSize(atlas, 0))));
    vec3 color = texel.rgb;

    if (tag == 5 || tag == 249) {
        if (bits.r > 3 && tag == 5) return texel;
        int letter = min(data / 10, 5);
        float lift = sin(seconds * 2.0943951 - float(letter) * 0.75);
        ivec2 from = cell + ivec2(0, int(floor(max(0.0, lift) * 2.0 + 0.5)));
        if (from.y >= textureSize(atlas, 0).y) return vec4(0.0);
        vec4 moved = texelFetch(atlas, from, 0);
        ivec3 b = ivec3(moved.rgb * 255.0 + 0.5);
        if (int(moved.a * 255.0 + 0.5) != 249 || (b.r & 3) * 32 + (b.g & 3) * 8 + (b.b & 7) != data) return vec4(0.0);
        color = moved.rgb;
        float s = mod(seconds * 96.0 - float(data) - float(from.y), 480.0);
        if (color.r > 0.92) color = mix(color, vec3(1.0), s < 2.0 || (s >= 6.0 && s < 8.0) ? 0.5 : s < 6.0 ? 1.0 : 0.0);
        return vec4(color, 1.0);
    }
    float cycle = mod(seconds, 8.0);
    float flash = cycle < 0.10 ? 1.0 : cycle < 0.20 ? 0.45 : cycle < 0.32 ? 0.0 : cycle < 0.44 ? 0.8 : cycle < 0.60 ? 0.35 : 0.0;
    if (tag == 250) {
        float behind = fract(seconds / 6.0 - float(data) / 128.0);
        float glow = behind < 0.025 ? 0.9 : behind < 0.05 ? 0.55 : behind < 0.085 ? 0.25 : 0.0;
        color = mix(color, vec3(1.0, 1.0, 0.94), max(glow, flash * 0.45));
    } else if (tag == 251) {
        color = mix(color, vec3(0.92, 0.96, 1.0), flash * 0.55);
    } else if (tag == 253) {
        color = mix(color, vec3(1.0), flash);
    } else if (tag == 243) {
        float blink = 0.5 + 0.5 * sin(seconds * 2.5132741 + float(data) * 0.0490874);
        if (blink < 0.12) return vec4(0.0);
        return vec4(color, blink > 0.55 ? 1.0 : 0.6);
    } else {
        float s = mod(seconds * 120.0 - float(cell.x + cell.y), 600.0);
        if (s < 5.0 || (s >= 7.0 && s < 9.0)) color = mix(color, vec3(1.0), 0.4);
    }
    return vec4(color, 1.0);
}

void main() {
    #ifdef IS_GRAYSCALE
    vec4 texColor = texture(Sampler0, texCoord0).rrrr;
    #else
    vec4 texColor = stormMenu(Sampler0, texCoord0, texture(Sampler0, texCoord0), GameTime * 1200.0);
    #endif

    vec4 color = texColor * vertexColor * ColorModulator;

    if (color.a < 0.1) {
        discard;
    }

    #ifdef OIT_ALPHA_ONLY
    executeAlphaOnlyPhase(gl_FragCoord.z, color.a);
    #else
    fragColor = calculateFinalColor(color);
    #endif
}
