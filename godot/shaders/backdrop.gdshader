shader_type spatial;
render_mode world_vertex_coords;
#include "world.gdshaderinc"
#include "frag.gdshaderinc"
varying vec3 v_n;
void vertex() { v_wp = VERTEX; v_n = NORMAL; }
void fragment() {
	vec2 n1 = texture(g_noise, v_wp.xz / 900.0).rg; vec3 n2 = texture(g_noise, v_wp.xz / 74.0).rgb; float st = clamp((.90 - normalize(v_n).y) * 5.0, 0.0, 1.0); vec3 fo = mix(vec3(.012, .022, .010), vec3(.032, .042, .014), n2.b), me = mix(vec3(.050, .058, .022), vec3(.034, .046, .016), n1.g);
	float hi = clamp((v_wp.y + n1.r * 340.0 - 980.0) / 260.0, 0.0, 1.0); vec3 g = mix(fo, me, clamp((n1.r - .56) * 7.0, 0.0, 1.0)); ALBEDO = mix(g, mix(vec3(.10, .095, .085), vec3(.17, .16, .145), n2.r), clamp(hi * .8 + st * .35, 0.0, 1.0)); ROUGHNESS = .95; SPECULAR = .1; COMMON(0.0)
}
#include "lit.gdshaderinc"
