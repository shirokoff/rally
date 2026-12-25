shader_type spatial;
#include "world.gdshaderinc"
#include "frag.gdshaderinc"
uniform sampler2D tex_d : source_color, filter_linear_mipmap_anisotropic; uniform sampler2D tex_n : filter_linear_mipmap_anisotropic; uniform sampler2D ground_d : source_color, filter_linear_mipmap_anisotropic;
uniform vec3 tint = vec3(1.0); uniform float moss = 0.0;
varying vec3 v_n; varying float v_above;
void vertex() { v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; v_n = normalize(mat3(MODEL_MATRIX) * NORMAL); v_above = v_wp.y - MODEL_MATRIX[3].y; }
void fragment() {
	vec4 d = texture(tex_d, UV); vec3 n = unpack_dx(texture(tex_n, UV)); float nz = texture(g_noise, v_wp.xz / 2.1).r; float mo = clamp((v_n.y + nz * .7 - 1.02) * 4.0, 0.0, 1.0) * moss;
	vec3 mt = texture(ground_d, v_wp.xz / 1.3).rgb * vec3(.52, .60, .20); ALBEDO = mix(d.rgb * tint, mt, mo); ROUGHNESS = mix(mix(.55, 1.0, d.a), 1.0, mo); SPECULAR = .3; NORMAL = normalize(TANGENT * n.x - BINORMAL * n.y + NORMAL * n.z); COMMON(v_above)
}
#include "lit.gdshaderinc"
