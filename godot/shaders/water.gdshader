shader_type spatial;
render_mode world_vertex_coords;
#include "world.gdshaderinc"
#include "frag.gdshaderinc"
uniform sampler2D tex_n : filter_linear_mipmap_anisotropic;
void vertex() { v_wp = VERTEX; }
void fragment() {
	vec3 n = unpack_dx(texture(tex_n, v_wp.xz / 23.0 + TIME * vec2(.012, .006))) + unpack_dx(texture(tex_n, v_wp.xz / 57.0 + TIME * vec2(-.004, .008))); n = normalize(n * vec3(.35, .35, 1.0));
	NORMAL = normalize((VIEW_MATRIX * vec4(n.x, n.z, n.y, 0.0)).xyz); ALBEDO = vec3(.012, .022, .026); ROUGHNESS = .07; SPECULAR = .5; COMMON(0.0)
}
#include "lit.gdshaderinc"
