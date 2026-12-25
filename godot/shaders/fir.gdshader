shader_type spatial;
render_mode cull_disabled, world_vertex_coords;
#include "fir.gdshaderinc"
uniform sampler2D tex_d : source_color, filter_linear_mipmap; uniform sampler2D tex_n : filter_linear_mipmap; uniform bool is_mid = false; uniform bool is_near = false;
varying flat float v_h; varying flat float v_out; varying flat float v_in; varying float v_above;
void vertex() {
	vec3 piv = MODEL_MATRIX[3].xyz; v_piv = piv; v_size = length(MODEL_MATRIX[1].xyz); float dist = distance(piv + MODEL_MATRIX[1].xyz * zc, CAMERA_POSITION_WORLD); v_h = tree_hash(piv); v_out = fade_at(is_near ? near_fade : far_fade, dist, v_h); v_in = is_mid ? fade_at(near_fade, dist, v_h) : 1.0;
	v_above = VERTEX.y - piv.y; float ph = (VERTEX.x + VERTEX.z) * .4 + TIME * .30; float sway = sin(ph * TAU) * v_above * .010, fl = sin((ph * 5.3 + VERTEX.y) * TAU) * .005; VERTEX += vec3(sway + fl, fl * .4, sway * .6); v_wp = VERTEX;
}
void fragment() {
	vec4 d = texture(tex_d, UV); float lod = max(textureQueryLod(tex_d, UV).x, 0.0); float no = fade_noise(FRAGCOORD.xy); if (d.a * (is_near || is_mid ? 1.0 + lod * .15 : 1.0) < (is_near || is_mid ? .38 : .56) || no < v_out || v_in < no) discard;
	vec3 c = fir_col(d.rgb, COLOR.r, v_h, v_wp); vec3 n = unpack_dx(texture(tex_n, UV)); vec3 vn = FRONT_FACING ? NORMAL : -NORMAL; ALBEDO = c; BACKLIGHT = c * vec3(1.1, 1.15, .36); ROUGHNESS = .72; SPECULAR = .22; AO = COLOR.r; NORMAL = normalize(TANGENT * n.x - BINORMAL * n.y + vn * n.z); LEAF(v_above) IRRADIANCE.rgb *= is_near || is_mid ? 1.3 : .8; v_bake *= through_crown(v_wp);
}
#include "leaf.gdshaderinc"
