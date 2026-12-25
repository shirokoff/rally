// Shared by every material: baked light, Unreal-style fog and Unreal's light response. Godot space, metres.
#include "sky_sh.gdshaderinc"
#include "fog.gdshaderinc"
global uniform sampler2D g_noise : filter_linear_mipmap_anisotropic, repeat_enable;
global uniform sampler2D g_shade : filter_linear, repeat_disable;       // metres above ground that lie in the sun's shadow: hills, trees
global uniform sampler2D g_shade_far : filter_linear, repeat_disable;
global uniform float g_frame;
global uniform mat4 g_car;                                             // world to car
global uniform float g_shadow_end;                                      // metres: live shadows hand over to baked ones here
global uniform vec4 g_tune;                                             // sky light, bounce, sun, spare: 1 = as designed

varying vec3 v_wp;
varying float v_bake;

float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
float fade_noise(vec2 frag) { return fract(ign(frag) + 0.61803 * mod(g_frame, 16.0)); }

// how much sun reaches a point according to the bake; above = height over the ground, live = 0 where the real tree shadows are drawn
#ifndef SUN_SIDE
#define SUN_SIDE 0.0
#endif
float baked_sun(vec3 wp, float above, float live) {
	vec2 uv = stage_uv(wp + SUN_DIR * SUN_SIDE); vec2 e = abs(uv - .5); float ins = 1.0 - smoothstep(.485, .5, max(e.x, e.y)); float up = above + SUN_SIDE * .27;
	vec2 s = texture(g_shade, uv).rg; float far = texture(g_shade_far, (wp.xz + 12800.0) / 25600.0).r;
	float in_ = (1.0 - smoothstep(.6, 4.5, s.r - up)) * (1.0 - .88 * live * smoothstep(.4, 3.0, s.g - up));
	return mix(1.0 - smoothstep(6.0, 45.0, far - above), in_, ins);
}
// how much of the sky the car hides from its own sills and from the ground under and beside it
// inside the car only the windows let sky light in
float cabin_shade(vec3 wp) { vec3 q = (g_car * vec4(wp, 1.0)).xyz; return abs(q.z) < .8 && q.x > -1.2 && q.x < 1.1 && q.y > .3 && q.y < 1.36 ? .6 : 1.0; }
float car_open(vec3 wp, float ny) {
	vec3 q = (g_car * vec4(wp, 1.0)).xyz; if (abs(q.x) > 3.4 || abs(q.z) > 2.4 || q.y > 1.0) return 1.0;
	vec2 e = max(abs(q.xz) - vec2(1.95, .86), vec2(0.0)); float o = (1.0 - smoothstep(-.25, .55, length(e))) * (1.0 - smoothstep(.28, .72, q.y)); return 1.0 - o * mix(.30, .72, abs(ny));
}
// light from the sky and from sunlit ground around; result multiplies the surface colour
vec3 ambient(vec3 n, vec3 wp, float above) {
	vec2 uv = stage_uv(wp); vec2 e = abs(uv - .5); float ins = 1.0 - smoothstep(.485, .5, max(e.x, e.y));
	vec2 l = mix(vec2(1.0, .5), texture(g_light, uv).rg, ins); float open = mix(l.r, 1.0, clamp(above / 22.0, 0.0, 1.0)); open = pow(open, 1.2);
	vec3 ground = vec3(.105, .085, .045) * (l.g * 13.0 * .2588 / 3.14159 * vec3(1.0, .62, .27) + sky_irr(vec3(0.0, 1.0, 0.0)) * open * .55);
	return sky_irr(n) * open * 1.0 * g_tune.x + ground * (.75 - .55 * n.y) * 2.4 * g_tune.y;
}
float d_ggx(float a2, float nh) { float d = (nh * a2 - nh) * nh + 1.0; return a2 / (3.14159 * d * d); }
vec3 ue_spec(vec3 n, vec3 v, vec3 l, float rough, vec3 f0) {
	vec3 h = normalize(v + l); float nl = clamp(dot(n, l), 0.0, 1.0), nv = clamp(abs(dot(n, v)) + 1e-5, 0.0, 1.0), nh = clamp(dot(n, h), 0.0, 1.0), vh = clamp(dot(v, h), 0.0, 1.0);
	float a = max(rough * rough, .0025), a2 = a * a; float vis = .5 / max(nl * (nv * (1.0 - a) + a) + nv * (nl * (1.0 - a) + a), 1e-4); float fc = pow(1.0 - vh, 5.0);
	return d_ggx(a2, nh) * vis * (clamp(50.0 * f0.g, 0.0, 1.0) * fc + (1.0 - fc) * f0) * nl;
}
