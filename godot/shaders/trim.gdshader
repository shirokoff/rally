shader_type spatial;
// cockpit trim: fine grain, wear and road dust lying on whatever faces up
#include "world.gdshaderinc"
#include "frag.gdshaderinc"
uniform vec3 color = vec3(.050, .048, .046); uniform float rough = .62; uniform float dust = .55;
varying vec3 v_lp; varying vec3 v_n;
void vertex() { v_lp = VERTEX * 100.0; v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; v_n = normalize(mat3(MODEL_MATRIX) * NORMAL); }
void fragment() {
	vec2 pq = vec2(v_lp.x + v_lp.y * .6, v_lp.z + v_lp.y * .8); vec2 g1 = texture(g_noise, pq * .021).rg, g2 = texture(g_noise, pq * .19).rg; float up = clamp(v_n.y, 0.0, 1.0); float du = clamp((up * up * .55 + g1.r * .75 - .62) * 2.0, 0.0, 1.0); du = clamp(du * dust + clamp((g2.g - .66) * 9.0, 0.0, 1.0) * up * .30, 0.0, 1.0);
	ALBEDO = mix(color * mix(.90, 1.12, g2.r), vec3(.20, .145, .090), du * .55); ROUGHNESS = mix(rough, .95, du); SPECULAR = .35; COMMON(1.0) IRRADIANCE.rgb *= cabin_shade(v_wp);
}
#include "lit.gdshaderinc"
