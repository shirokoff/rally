global uniform sampler2D g_light : filter_linear, repeat_disable;       // open sky seen from the ground, sunlight on the ground nearby
const vec3 SUN_DIR = vec3(.860653, .258819, .438524);
const float HALF_M = 1512.0;
vec2 stage_uv(vec3 p) { return (p.xz + HALF_M) / (2.0 * HALF_M); }
// Unreal's exponential height fog, same numbers as the level; returns colour and strength for FOG
vec4 ue_fog(vec3 wp, vec3 cam) {
	const float DENS = 1.1e-3, FALL = 4.5e-3, H0 = 45.0, START = 25.0, DSTART = 30.0; const float LN2 = .693147;
	vec3 d = wp - cam; float len = length(d); vec3 dir = d / max(len, 1e-3); float ex = min(START / max(len, 1e-3), 1.0); float dz = d.y * (1.0 - ex), rl = (1.0 - ex) * len;
	float o = DENS * exp2(-FALL * (cam.y + d.y * ex - H0)); float f = max(-127.0, FALL * dz); float li = abs(f) > .01 ? (1.0 - exp2(-f)) / f : LN2 - .5 * LN2 * LN2 * f; float sh = o * li;
	float k = max(clamp(exp2(-sh * rl), 0.0, 1.0), .07); float sd = clamp(dot(dir, SUN_DIR), 0.0, 1.0); float dk = 1.0 - clamp(exp2(-sh * max(rl - DSTART, 0.0)), 0.0, 1.0);
	vec3 c = vec3(.24, .33, .48) * (1.0 - k) + vec3(1.15, .58, .24) * pow(sd, 11.0) * dk;
	// the glow of the sun in the first ninety metres (Unreal's volumetric fog)
	float nd = min(len, 90.0); float vo = DENS * .7 * exp2(-FALL * (cam.y - H0)) * max(nd - 6.0, 0.0); float g = .75; float ph = (1.0 - g * g) / (12.566 * pow(1.0 + g * g - 2.0 * g * dot(dir, SUN_DIR), 1.5));
	c += vec3(1.0, .605, .27) * 13.0 * 2.2 * ph * vo * texture(g_light, stage_uv(cam)).g * .4;
	float a = max(1.0 - k, 1e-4); return vec4(c / a, a);
}
