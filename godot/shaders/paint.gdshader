shader_type spatial;
render_mode cull_disabled;
// livery + glass mask + mud creeping up from the sills + scratches (vertex red) + cracked glass
#include "world.gdshaderinc"
#include "frag.gdshaderinc"
uniform sampler2D livery : source_color, filter_linear_mipmap_anisotropic; uniform sampler2D livery_mask : filter_linear_mipmap;
uniform float dirt = .35; uniform float crack = 0.0; uniform float coat = 1.0; uniform float lift = 0.0;
varying vec3 v_lp; varying float v_coat;
void vertex() { v_lp = VERTEX * 100.0; v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec3 d = texture(livery, UV).rgb; float gl = texture(livery_mask, UV).r; vec3 n1 = texture(g_noise, UV * 9.0).rgb, n2 = texture(g_noise, UV * 41.0).rgb;
	float lo = clamp((92.0 - v_lp.y) / 78.0, 0.0, 1.0), back = clamp((-130.0 - v_lp.x) / 90.0, 0.0, 1.0); float dm = clamp(((lo + back * .35) * (.35 + dirt * .9) + (n1.r + n2.b * .45) * .62 - .92) * 2.6, 0.0, 1.0); dm = clamp(dm + n2.b * dirt * .16, 0.0, 1.0);
	float sc = clamp((COLOR.r + n2.g * .75 - .85) * 5.0, 0.0, 1.0) * clamp(COLOR.r * 4.0, 0.0, 1.0); vec3 c = mix(d, vec3(.10, .10, .105), sc); c = mix(c, mix(vec3(.115, .078, .046), vec3(.22, .16, .10), n2.r), dm * .92);
	float cr = gl * crack * clamp((.016 - abs(n1.g - .5)) * 60.0 + (.022 - abs(n2.r - .5)) * 26.0, 0.0, 1.0); c = mix(c, vec3(.6, .62, .62), cr); float ro = mix(mix(.34, .07, gl), .95, max(dm, sc));
	ALBEDO = c; ROUGHNESS = mix(ro, .6, cr); METALLIC = sc * .7; SPECULAR = coat * .5; v_coat = (1.0 - max(dm, sc)) * .9 * coat; CLEARCOAT = v_coat; CLEARCOAT_ROUGHNESS = .06; EMISSION = c * lift; COMMON(max(v_lp.y * .01, 0.0))
}
void light() {
	float at = ATTENUATION; if (LIGHT_IS_DIRECTIONAL) at *= v_bake; vec3 e = LIGHT_COLOR / PI * at; float nl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0); DIFFUSE_LIGHT += e * nl / PI * (1.0 - v_coat * .08);
	SPECULAR_LIGHT += e * (ue_spec(NORMAL, VIEW, LIGHT, ROUGHNESS, mix(vec3(.08 * SPECULAR_AMOUNT), ALBEDO, METALLIC)) + ue_spec(NORMAL, VIEW, LIGHT, .10, vec3(.04)) * v_coat);
}
