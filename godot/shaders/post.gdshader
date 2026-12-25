shader_type canvas_item;
render_mode unshaded, blend_disabled;
// Unreal's picture finishing with the same settings as the level's post-process volume: exposure, local exposure, bloom, vignette, grading, film curve, sharpening
uniform sampler2D view : filter_linear, repeat_disable; uniform sampler2D small : filter_linear, repeat_disable; uniform sampler2D adapted : filter_nearest; uniform float bias = -.45; uniform float vignette = .4; uniform float sharpen = 1.1; uniform float local_ = 1.0; uniform bool raw = false; const float S = 128.0;      // the engine clips its picture at 1, so it is drawn 128 times darker
 uniform float grain = 0.0;
const mat3 S2A = mat3(vec3(.6131324, .0701934, .0206155), vec3(.3395380, .9163940, .1095730), vec3(.0474166, .0134526, .8698145));        // sRGB -> AP1
const mat3 A2S = mat3(vec3(1.7048586, -.1300768, -.0239640), vec3(-.6217160, 1.1407357, -.1289755), vec3(-.0832994, -.0105598, 1.1530140));
const mat3 AP12AP0 = mat3(vec3(.6954522, .0447946, -.0055259), vec3(.1406787, .8596711, .0040252), vec3(.1638691, .0955343, 1.0015007)); const mat3 AP02AP1 = mat3(vec3(1.4514393, -.0765538, .0083161), vec3(-.2365107, 1.1762297, -.0060324), vec3(-.2149286, -.0996759, .9977163));
const mat3 BLUE = mat3(vec3(.9404372, .0083786, .0005471), vec3(-.0183068, .8286600, -.0008834), vec3(.0778696, .1629614, 1.0003362)); const mat3 BLUEI = mat3(vec3(1.06318, -.0106337, -.000590887), vec3(.0233956, 1.20632, .00105248), vec3(-.0865726, -.19569, .999538));
const vec3 LUM = vec3(.2722287, .6740818, .0536895);
vec3 grade(vec3 c) {
	float l = dot(c, LUM); float hi = smoothstep(.5, 1.0, l), lo = 1.0 - smoothstep(0.0, .09, l), mi = 1.0 - hi - lo; vec3 k = max(vec3(0.0), mix(vec3(l), c, vec3(1.0, .97, .93))); k = pow(k / .18, vec3(1.14)) * .18;
	return k * (vec3(.88, 1.0, 1.04) * lo + mi + vec3(1.08, 1.0, .90) * hi);
}
vec3 film(vec3 ap1) {
	vec3 a = AP12AP0 * ap1; float mx = max(a.r, max(a.g, a.b)), mn = min(a.r, min(a.g, a.b)), sat = (max(mx, 1e-10) - max(mn, 1e-10)) / max(mx, 1e-2); float ch = sqrt(max(a.b * (a.b - a.g) + a.g * (a.g - a.r) + a.r * (a.r - a.b), 0.0)); float yc = (a.b + a.g + a.r + 1.75 * ch) / 3.0;
	float x = (sat - .4) / .2, t = max(1.0 - abs(x / 2.0), 0.0); float s = .5 * (1.0 + sign(x) * (1.0 - t * t)); float gg = .05 * s; a *= 1.0 + (yc <= .08 * 2.0 / 3.0 ? gg : yc >= .16 ? 0.0 : gg * (.08 / yc - .5));
	float hue = (a.r == a.g && a.g == a.b) ? 0.0 : degrees(atan(sqrt(3.0) * (a.g - a.b), 2.0 * a.r - a.g - a.b)); if (hue < 0.0) hue += 360.0; if (hue > 180.0) hue -= 360.0; float hw = smoothstep(0.0, 1.0, 1.0 - abs(2.0 * hue / 135.0)); hw *= hw; a.r += hw * sat * (.03 - a.r) * .18;
	vec3 w = max(vec3(0.0), AP02AP1 * a); w = mix(vec3(dot(w, LUM)), w, .96);
	const float SL = .92, TOE = .62, SH = .26, BC = 0.0, WC = .04; const float ts = 1.0 + BC - TOE, ss = 1.0 + WC - SH; float bt = (.18 + BC) / ts - 1.0; float tm = log(.18) / log(10.0) - .5 * log((1.0 + bt) / (1.0 - bt)) * (ts / SL); float st = (1.0 - TOE) / SL - tm, sm = SH / SL - st;
	vec3 lc = log(max(w, vec3(1e-10))) / log(10.0), sc = SL * (lc + st); vec3 tc = -BC + 2.0 * ts / (1.0 + exp(-2.0 * SL / ts * (lc - tm))), hc = 1.0 + WC - 2.0 * ss / (1.0 + exp(2.0 * SL / ss * (lc - sm))); tc = mix(sc, tc, lessThan(lc, vec3(tm))); hc = mix(sc, hc, greaterThan(lc, vec3(sm)));
	vec3 q = clamp((lc - tm) / (sm - tm), 0.0, 1.0); if (sm < tm) q = 1.0 - q; q = (3.0 - 2.0 * q) * q * q; vec3 o = mix(tc, hc, q); return max(vec3(0.0), mix(vec3(dot(o, LUM)), o, .93));
}
void fragment() {
	vec2 px = TEXTURE_PIXEL_SIZE; px = 1.0 / vec2(textureSize(view, 0)); vec3 c = texture(view, UV).rgb * S;
	if (!raw) {
		vec3 n = texture(view, UV + vec2(px.x, 0.0)).rgb * S, s = texture(view, UV - vec2(px.x, 0.0)).rgb * S, e = texture(view, UV + vec2(0.0, px.y)).rgb * S, w = texture(view, UV - vec2(0.0, px.y)).rgb * S;
		// sharpen in a compressed scale so bright leaves do not ring
		float k = exp2(texelFetch(adapted, ivec2(0), 0).r + bias); vec3 cc = c * k / (1.0 + c * k); vec3 av = (n * k / (1.0 + n * k) + s * k / (1.0 + s * k) + e * k / (1.0 + e * k) + w * k / (1.0 + w * k)) * .25; float d = dot(cc - av, vec3(.3, .59, .11)) * sharpen * .8; vec3 sh = clamp(cc + d, vec3(0.0), vec3(.995)); c = max(sh / (1.0 - sh), vec3(0.0));
		float base = texture(small, UV).r + log2(k), mid = log2(.18), ev = base - mid; c *= exp2(ev * ((ev > 0.0 ? .75 : .85) - 1.0) * local_);
		vec2 v = (UV * 2.0 - 1.0) * vec2(1.0, px.x / px.y) * 1.2 * vignette; float m = 1.0 / (1.0 + dot(v, v)); c *= m * m;
		c = S2A * c; float l = dot(c, LUM); vec3 cr = c / max(l, 1e-6) - 1.0; float ex = (1.0 - exp2(-4.0 * dot(cr, cr))) * (1.0 - exp2(-4.0 * l * l)); const mat3 WIDE = mat3(vec3(1.3792145, -.0693361, -.0021586), vec3(-.3088682, 1.0822950, -.0454653), vec3(-.0703466, -.0129589, 1.0476239)); c = mix(c, WIDE * c, ex);
		c = grade(c); c = mix(c, BLUE * c, .6); c = film(c); c = mix(c, BLUEI * c, .6); c = max(A2S * c, vec3(0.0));
		c += vec3(.0050, .0056, .0042) * exp(-c * 22.0);      // light scattered in the lens: Unreal's darkest tones never reach black
		c = mix(1.055 * pow(c, vec3(1.0 / 2.4)) - .055, c * 12.92, lessThan(c, vec3(.0031308)));
	}
	COLOR = vec4(c, 1.0);
}
