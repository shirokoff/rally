shader_type spatial;
// what puddles mirror: first whatever is on screen, then the hills from the height map, then the sky. Like Unreal it leaves out trees that are off screen
render_mode world_vertex_coords, unshaded, blend_mix, depth_draw_never, shadows_disabled;
#include "world.gdshaderinc"
#include "frag.gdshaderinc"
#include "road.gdshaderinc"
uniform sampler2D screen : hint_screen_texture, filter_linear, repeat_disable; uniform sampler2D depth_t : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D hills : filter_linear, repeat_disable; uniform vec2 zrange; uniform sampler2D pano : filter_linear_mipmap, repeat_enable; uniform vec3 hill = vec3(.16, .14, .055);
void vertex() { v_wp = VERTEX; }
float scene_z(vec2 uv, mat4 inv) { vec4 p = inv * vec4(uv * 2.0 - 1.0, textureLod(depth_t, uv, 0.0).r, 1.0); return -p.z / max(p.w, 1e-7); }
vec3 to_screen(vec3 p, mat4 proj) { vec4 c = proj * vec4(p, 1.0); return vec3(c.xy / c.w * .5 + .5, c.w); }
bool outside(vec2 u) { return any(lessThan(u, vec2(.002))) || any(greaterThan(u, vec2(.998))); }
void fragment() {
	vec4 vc = COLOR; if (vc.g < .14) discard;
	vec2 uv0 = v_wp.xz / 2.3; vec2 nz = texture(g_noise, v_wp.xz / 5.1).rg; vec2 dx = dFdx(uv0) * .42, dy = dFdy(uv0) * .42; vec3 toe = normalize(CAMERA_POSITION_WORLD - v_wp);
	vec2 uv = relief(uv0, toe, mix(.020, .008, vc.r), -VERTEX.z).xy; float ha = textureGrad(loose_d, uv, dx, dy).a; if (vc.a + ha * .75 - .66 < .12) discard;
	float ru = clamp((vc.r * 1.35 + (nz.r - .5) * .55 - ha * .42) * 2.2 - .12, 0.0, 1.0); float pu = clamp((puddle_level(vc.g, nz.g, mix(ha, .35, ru)) - .64) * 7.0, 0.0, 1.0); if (pu < .01) discard;
	vec3 r = reflect(-toe, vec3(0.0, 1.0, 0.0)), rv = normalize((VIEW_MATRIX * vec4(r, 0.0)).xyz), col = vec3(0.0); float no = fade_noise(FRAGCOORD.xy), got = 0.0, t = .06, last = 0.0, left = -1.0;
	for (int i = 0; i < 44; ++i) {
		float tt = t * (1.0 + .16 * no); vec3 q = to_screen(VERTEX + rv * tt, PROJECTION_MATRIX); if (q.z < .05 || outside(q.xy)) { left = last; break; }
		float z = scene_z(q.xy, INV_PROJECTION_MATRIX), gap = q.z - z;
		if (gap > .015 && gap < .05 + (tt - last) * 1.1) {
			float a = last, b = tt; for (int k = 0; k < 5; ++k) { float m = (a + b) * .5; vec3 w = to_screen(VERTEX + rv * m, PROJECTION_MATRIX); if (w.z > scene_z(w.xy, INV_PROJECTION_MATRIX) + .01) b = m; else a = m; }
			vec3 hh = to_screen(VERTEX + rv * b, PROJECTION_MATRIX); vec2 h = hh.xy; if (hh.z - scene_z(h, INV_PROJECTION_MATRIX) > .06 + b * .02) { last = tt; t = t * 1.15 + .025; continue; } vec2 e = min(h, 1.0 - h); got = smoothstep(0.0, .05, min(e.x, e.y)); col = textureLod(screen, h, 0.0).rgb; if (got < 1.0) left = b; break;
		}
		last = tt; t = t * 1.15 + .025; if (t > 90.0) break;
	}
	if (got < 1.0) {
		vec3 d = normalize(vec3(r.x, max(r.y, .02), r.z)); vec2 pu_ = vec2(.6025 + (atan(d.z, d.x) - .4712389) / TAU + 123.2 / 360.0, acos(clamp(d.y, -1.0, 1.0)) / PI);
		vec3 far = textureLod(pano, pu_, 4.5).rgb * 1.65 * vec3(1.0, .90, .88); float s = max(left >= 0.0 ? left : last, 1.0);
		for (int i = 0; i < 40; ++i) {
			vec3 p = v_wp + r * s * (1.0 + .06 * no); vec2 cu = stage_uv(p); if (outside(cu)) break;
			float over = mix(zrange.x, zrange.y, textureLod(hills, cu, 0.0).r) - p.y; if (over > 1.2) { vec3 c = hill * (ambient(vec3(0.0, 1.0, 0.0), p, 0.0) + 13.0 / 3.14159 * .45 * vec3(1.0, .62, .27) * baked_sun(p, 0.0, 0.0)); vec4 f = ue_fog(p, v_wp); far = mix(far, mix(c, f.rgb, f.a), smoothstep(1.2, 2.4, over)); break; }
			s = s * 1.07 + .5; if (s > 500.0) break;
		}
		col = mix(far, col, got);
	}
	float fr = .04 + .96 * pow(1.0 - clamp(toe.y, 0.0, 1.0), 5.0); ALBEDO = col; ALPHA = pu * fr; FOG = ue_fog(v_wp, CAMERA_POSITION_WORLD);
}
