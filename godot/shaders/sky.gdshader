shader_type sky;
#include "fog.gdshaderinc"
uniform sampler2D pano : filter_linear_mipmap, repeat_enable; uniform vec3 gain = vec3(.74, .76, .82); uniform float light_gain = 1.9;
const vec3 SUN = vec3(.8776, .174, .4472);
const float TURN = 123.2 / 360.0;      // the reflected sky stands this far round from the visible one, as in the Unreal level
vec2 pano_uv(vec3 d) { return vec2(.6025 + (atan(d.z, d.x) - .4712389) / TAU, acos(clamp(d.y, -1.0, 1.0)) / PI); }
void sky() {
	vec3 d = EYEDIR;
	if (AT_CUBEMAP_PASS) {      // what surfaces reflect: the sky down to a dark line of trees, then ground
		vec3 s = textureLod(pano, pano_uv(normalize(vec3(d.x, max(d.y, .02), d.z))) + vec2(TURN, 0.0), 2.0).rgb * light_gain * vec3(1.0, .875, .835); vec3 ground = vec3(.10, .085, .055); COLOR = mix(ground, s, smoothstep(.02, .30, d.y + .06 * sin(atan(d.z, d.x) * 9.0)));
	} else {
		vec3 e = textureGrad(pano, pano_uv(d), vec2(.0002, 0.0), vec2(0.0, .0004)).rgb; float sd = clamp(dot(d, SUN), 0.0, 1.0); COLOR = pow(e, vec3(1.35)) * mix(vec3(.93, .95, 1.0), vec3(1.75, .95, .50), pow(sd, 9.0)) * gain;
		vec4 f = ue_fog(POSITION + d * 16000.0, POSITION); COLOR = mix(COLOR, f.rgb, f.a);
	}
}
