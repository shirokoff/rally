shader_type spatial;
render_mode cull_disabled;
#include "world.gdshaderinc"
#include "frag.gdshaderinc"
uniform vec3 color = vec3(.5); uniform float rough = .5; uniform float metal = 0.0; uniform float glow = 0.0; uniform float spec = .5; uniform sampler2D tex_d : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
varying float v_above;
void vertex() { v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; v_above = v_wp.y - MODEL_MATRIX[3].y; }
void fragment() { ALBEDO = texture(tex_d, UV).rgb * color; ROUGHNESS = rough; METALLIC = metal; SPECULAR = spec; EMISSION = color * glow; COMMON(max(v_above, 0.0)) IRRADIANCE.rgb *= cabin_shade(v_wp);
	vec3 q = (g_car * vec4(v_wp, 1.0)).xyz; if (metal > .5 && q.x < -1.7 && q.y < .5 && abs(q.z) < .5) { ALBEDO *= .22; ROUGHNESS = .6; }      // sooty exhaust
	if (q.y < .42 && abs(q.x) < .92 && abs(q.z) > .6 && abs(q.z) < 1.15) { ALBEDO *= .35; SPECULAR *= .2; ROUGHNESS = max(ROUGHNESS, .85); IRRADIANCE.rgb *= .45; AO *= .45; }      // sills sit in the car's own shade
 }
#include "lit.gdshaderinc"
