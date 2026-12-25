shader_type spatial;
#include "fir.gdshaderinc"
uniform sampler2D tex_d : source_color, filter_linear_mipmap; uniform sampler2D tex_n : filter_linear_mipmap; uniform bool is_mid = false; uniform bool is_near = false; uniform vec3 tint = vec3(1.0, .92, .84);
varying flat float v_out; varying flat float v_in; varying float v_above;
void vertex() { vec3 piv = MODEL_MATRIX[3].xyz; float dist = distance(piv + MODEL_MATRIX[1].xyz * zc, CAMERA_POSITION_WORLD), h = tree_hash(piv); v_out = fade_at(is_near ? near_fade : far_fade, dist, h); v_in = is_mid ? fade_at(near_fade, dist, h) : 1.0; v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; v_above = v_wp.y - piv.y; }
void fragment() {
	float no = fade_noise(FRAGCOORD.xy); if (no < v_out || v_in < no) discard; vec4 d = texture(tex_d, UV); vec3 n = unpack_dx(texture(tex_n, UV)); ALBEDO = d.rgb * tint; ROUGHNESS = mix(.55, 1.0, d.a); SPECULAR = .3; NORMAL = normalize(TANGENT * n.x - BINORMAL * n.y + NORMAL * n.z); COMMON(v_above)
}
#include "lit.gdshaderinc"
