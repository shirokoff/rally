shader_type spatial;
render_mode cull_disabled, world_vertex_coords;
// grass, ferns, shrubs, flowers
#include "world.gdshaderinc"
#include "frag.gdshaderinc"
uniform sampler2D tex_d : source_color, filter_linear_mipmap; uniform sampler2D tex_n : filter_linear_mipmap;
uniform vec3 tint_a = vec3(1.0); uniform vec3 tint_b = vec3(1.2, .95, .6); uniform vec3 trans = vec3(1.5, 1.45, .55); uniform float wind = .05; uniform float flutter = .5; uniform vec2 fade_out = vec2(1e5, 2e5);
varying vec3 v_hue; varying float v_above; varying float v_fade;
void vertex() {
	vec3 piv = MODEL_MATRIX[3].xyz; v_wp = VERTEX; v_above = VERTEX.y - piv.y; float rnd = fract(sin(dot(piv.xz, vec2(12.9898, 78.233))) * 43758.5453); v_hue = mix(tint_a, tint_b, pow(rnd, 1.6));
	float ph = (VERTEX.x + VERTEX.z) * .4 + TIME * .30; float sway = sin(ph * TAU) * v_above * wind, fl = sin((ph * 5.3 + VERTEX.y) * TAU) * flutter * .01; VERTEX += vec3(sway + fl, fl * .4, sway * .6); v_wp = VERTEX;
	v_fade = clamp((distance(piv, CAMERA_POSITION_WORLD) - fade_out.x) / max(fade_out.y - fade_out.x, .01), 0.0, 1.0);
}
void fragment() {
	vec4 d = texture(tex_d, UV); float lod = max(textureQueryLod(tex_d, UV).x, 0.0); if (d.a * (1.0 + lod * .28) < .38 || (v_fade > 0.0 && v_fade > fade_noise(FRAGCOORD.xy))) discard;
	vec3 c = d.rgb * v_hue * mix(.72, 1.28, texture(g_noise, v_wp.xz / 43.0).g); vec3 n = unpack_dx(texture(tex_n, UV)); float s = FRONT_FACING ? 1.0 : -1.0;
	ALBEDO = c; BACKLIGHT = c * trans; ROUGHNESS = .72; SPECULAR = .22; NORMAL = normalize((TANGENT * n.x - BINORMAL * n.y) * s + NORMAL * n.z); LEAF(v_above) IRRADIANCE.rgb *= 1.25;
}
#include "leaf.gdshaderinc"
