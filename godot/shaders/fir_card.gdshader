shader_type spatial;
render_mode cull_disabled, world_vertex_coords;
#include "fir.gdshaderinc"
uniform sampler2D tex_d : source_color, filter_linear_mipmap, repeat_disable; uniform sampler2D tex_o : filter_linear_mipmap, repeat_disable; uniform float half_w = 3.2; uniform float shade = .82;
varying flat float v_h; varying flat float v_f; varying flat vec3 v_cam; varying flat vec3 v_ax; varying flat vec3 v_ay; varying flat vec3 v_az; varying float v_above;
void vertex() {
	v_piv = MODEL_MATRIX[3].xyz; v_size = length(MODEL_MATRIX[1].xyz); vec3 piv = MODEL_MATRIX[3].xyz, ax = MODEL_MATRIX[0].xyz, ay = MODEL_MATRIX[2].xyz; v_ax = ax; v_ay = ay; v_az = MODEL_MATRIX[1].xyz; vec3 to = CAMERA_POSITION_WORLD - piv; float dist = distance(piv + v_az * zc, CAMERA_POSITION_WORLD); v_h = tree_hash(piv); v_f = fade_at(far_fade, dist, v_h);
	vec3 cam = normalize(vec3(to.x, 0.0, to.z)); v_cam = cam; float y = (UV.x - .5) * 2.0 * half_w; vec3 r = vec3(cam.z, 0.0, -cam.x); float push = min(half_w * .8 * length(ax), dist * .2); float k = 1.0 - push / max(dist, .01);
	VERTEX += r * (y * length(ay) * k) - ay * y + cam * push; v_wp = VERTEX; v_above = VERTEX.y - piv.y;
}
void fragment() {
	float no = fade_noise(FRAGCOORD.xy); if (v_f < no + .0001) discard;
	float a = atan(dot(v_cam, v_ay), dot(v_cam, v_ax)) / TAU * 8.0; float v = floor(a + fract(no * 7.13 + .37)); v -= 8.0 * floor(v / 8.0); vec2 cell = vec2((v + clamp(UV.x, 0.002, .998)) / 8.0, UV.y), dx = dFdx(UV) * vec2(.125, 1.0), dy = dFdy(UV) * vec2(.125, 1.0);
	vec4 d = textureGrad(tex_d, cell, dx, dy), o = textureGrad(tex_o, cell, dx, dy); if (d.a < mix(.38, .86, fract(no * 5.27 + .19)) || UV.y * mix(1.2, 2.1, d.a) + .025 < abs(UV.x - .5) * 2.0) discard;
	vec3 c = fir_col(d.rgb, pow(o.a, 1.35), v_h, v_wp) * shade; vec3 nl = o.rgb * 2.0 - 1.0; vec3 n = normalize(v_ax * nl.r + v_ay * nl.g + v_az * nl.b);
	ALBEDO = c; BACKLIGHT = c * vec3(.66, .69, .22); ROUGHNESS = .72; SPECULAR = .22; AO = o.a; NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz); LEAF(v_above) v_bake *= through_crown(v_wp);
}
#include "leaf.gdshaderinc"
