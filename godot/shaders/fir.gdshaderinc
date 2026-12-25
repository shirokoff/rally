// spruce: three levels of detail and a picture card, dissolving into each other with opposite halves of one noise pattern
#define SUN_SIDE 3.5
#include "world.gdshaderinc"
#include "frag.gdshaderinc"
uniform float zc = 9.0;            // metres: half the tree's height, distances are measured from there
uniform vec4 near_fade = vec4(14.0, 2.0, 4.0, 0.0);
uniform vec4 far_fade = vec4(55.0, 20.0, 18.0, 0.0);
uniform float crown = 3.6;         // metres: half the tree's width
varying flat vec3 v_piv; varying flat float v_size;
// a tree shades its own far side: how much sun is left after the way through the crown
float through_crown(vec3 wp) {
	vec2 s = vec2(.891, .454), o = wp.xz - v_piv.xz; float r = crown * v_size * (1.08 - .95 * clamp((wp.y - v_piv.y) / (zc * 2.2 * v_size), 0.0, 1.0)), b = dot(o, s); return exp(-max(sqrt(max(r * r - dot(o, o) + b * b, 0.0)) - b, 0.0) * .40 / max(v_size, .3));
}
global uniform float g_lod;         // above 1: lighter trees sooner
float tree_hash(vec3 piv) { return fract(fract(piv.x * .1371) * 17.3 + fract(piv.z * .0913) * 31.7); }
float fade_at(vec4 f, float dist, float h) { return clamp((dist * g_lod - f.x - h * f.y) / f.z, 0.0, 1.0); }
vec3 fir_col(vec3 d, float occ, float h, vec3 wp) { return d * mix(vec3(.66, .90, .54), vec3(1.0, 1.02, .46), pow(h, 1.6)) * mix(.72, 1.28, texture(g_noise, wp.xz / 43.0).g) * mix(.10, 1.25, occ); }
