shader_type spatial;
render_mode skip_vertex_transform;
// flying gravel: thrown once by the game, bounces worked out here against the ground height where it was thrown
#include "world.gdshaderinc"
#include "frag.gdshaderinc"
uniform sampler2D tex_d : source_color, filter_linear_mipmap; uniform sampler2D tex_n : filter_linear_mipmap; uniform float now = 0.0;
void vertex() {
	vec3 lp = VERTEX; vec3 p = MODEL_MATRIX[3].xyz, v = MODEL_MATRIX[0].xyz, ax = MODEL_MATRIX[1].xyz; float ground = MODEL_MATRIX[2].x, size = MODEL_MATRIX[2].y, life = INSTANCE_CUSTOM.x, age = now - INSTANCE_CUSTOM.y; float t = age, spin = 0.0, sp = length(ax);
	if (age > life || life <= 0.0 || age < 0.0) { size = 0.0; p = vec3(0.0, -1e4, 0.0); }
	else for (int i = 0; i < 4; ++i) {
		float hit = (v.y + sqrt(max(v.y * v.y + 19.62 * max(p.y - ground, 0.0), 0.0))) / 9.81; float s = min(t, hit); p += v * s + vec3(0.0, -4.905 * s * s, 0.0); spin += sp * s; t -= s; if (t <= 0.0) break;
		v.y = (v.y - 9.81 * s) * -.32; v.xz *= .55; sp *= .6; p.y = ground; if (v.y < .29 || i == 3) break;
	}
	vec3 a = normalize(ax + vec3(.001)); float cs = cos(spin), sn = sin(spin); vec3 q = lp * size; q = q * cs + cross(a, q) * sn + a * dot(a, q) * (1.0 - cs); vec3 n = normalize(lp); n = n * cs + cross(a, n) * sn + a * dot(a, n) * (1.0 - cs); v_wp = p + q; VERTEX = (VIEW_MATRIX * vec4(v_wp, 1.0)).xyz; NORMAL = mat3(VIEW_MATRIX) * n;
}
void fragment() { vec4 d = texture(tex_d, UV); ALBEDO = d.rgb * vec3(.92, .92, .88); ROUGHNESS = .9; SPECULAR = .3; COMMON(.2) }
#include "lit.gdshaderinc"
