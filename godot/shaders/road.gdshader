shader_type spatial;
render_mode world_vertex_coords;
#include "world.gdshaderinc"
#include "frag.gdshaderinc"
#include "road.gdshaderinc"
global uniform float g_puddles;      // 1: puddles.gdshader draws the reflections
varying vec3 v_n;
void vertex() { v_wp = VERTEX; v_n = NORMAL; }
void fragment() {
	vec4 vc = COLOR; vec2 uv0 = v_wp.xz / 2.3; float depth = -VERTEX.z; vec2 nz = texture(g_noise, v_wp.xz / 5.1).rg; float big = texture(g_noise, v_wp.xz / 47.0).g;
	vec2 dx = dFdx(uv0) * .42, dy = dFdy(uv0) * .42; vec3 pom = relief(uv0, normalize(CAMERA_POSITION_WORLD - v_wp), mix(.020, .008, vc.r), depth); vec2 uv = pom.xy; float sh = pom.z;
	vec4 a = textureGrad(loose_d, uv, dx, dy), b = textureGrad(line_d, uv, dx, dy); float near = clamp(1.25 - depth / 13.0, 0.0, 1.0); vec2 ug = uv * 4.3 + .37; vec4 g = textureGrad(loose_d, ug, dx * 4.3, dy * 4.3);
	if (vc.a + a.a * .75 - .66 < fade_noise(FRAGCOORD.xy) * .25) discard;
	float ru = clamp((vc.r * 1.35 + (nz.r - .5) * .55 - a.a * .42) * 2.2 - .12, 0.0, 1.0); vec3 c = mix(a.rgb * vec3(1.08, 1.12, 1.12), b.rgb * vec3(1.42, 1.40, 1.30), ru);
	c *= mix(.80, 1.18, big); c *= mix(vec3(1.0), vec3(1.05, .99, .88), nz.g); c *= mix(.40, 1.0, sh); c *= mix(1.0, mix(.52, 1.42, g.a), near * .85);
	float hgt = mix(a.a, .35, ru), pw = puddle_level(vc.g, nz.g, hgt), pu = clamp((pw - .64) * 7.0, 0.0, 1.0), damp = clamp((pw - .32) * 2.2, 0.0, 1.0); c *= mix(1.0, .50, damp);
	vec2 fl = mix(unpack_dx(textureGrad(loose_n, uv, dx, dy)).xy, unpack_dx(textureGrad(line_n, uv, dx, dy)).xy, ru) + unpack_dx(textureGrad(loose_n, ug, dx * 4.3, dy * 4.3)).xy * near * .55;
	vec3 n = normalize(mix(normalize(v_n) + vec3(fl.x, 0.0, fl.y) * 1.25, vec3(0.0, 1.0, 0.0), pu)); NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = c; ROUGHNESS = mix(mix(.94, .5, damp), .06, pu); SPECULAR = mix(.28, .5, damp); AO = mix(mix(.45, 1.0, hgt), 1.0, ru); COMMON(0.0) RADIANCE = vec4(0.0, 0.0, 0.0, pu * g_puddles);
}
#include "lit.gdshaderinc"
