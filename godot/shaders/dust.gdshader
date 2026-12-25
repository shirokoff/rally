shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, unshaded, world_vertex_coords, shadows_disabled;
// a puff is written once when it is born; the drag and wind it feels have an exact solution, so the graphics card moves it
#include "world.gdshaderinc"
#include "frag.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap; uniform sampler2D depth_tex : hint_depth_texture, filter_nearest; uniform float now = 0.0;
varying vec2 v_uv; varying float v_a; varying float v_kind; varying vec3 v_light;
void vertex() {
	// columns: position+birth, velocity+life, size0 size1 alpha rot, spin seed kind
	vec3 p0 = MODEL_MATRIX[3].xyz, vel = MODEL_MATRIX[0].xyz; vec3 b = MODEL_MATRIX[1].xyz, c = MODEL_MATRIX[2].xyz; float life = INSTANCE_CUSTOM.x, age = now - INSTANCE_CUSTOM.y, spin = INSTANCE_CUSTOM.z, seed = INSTANCE_CUSTOM.w; float t = age / max(life, .01);
	float kind = c.x; vec3 wind = vec3(.70, .12 + kind * 1.3, .45); float k = 1.9; vec3 p = p0 + wind * age + (vel - wind) * (1.0 - exp(-k * age)) / k; float sz = mix(b.x, b.y, sqrt(clamp(t, 0.0, 1.0))); vec3 d = CAMERA_POSITION_WORLD - p; float dist = length(d); vec3 n = d / max(dist, .01), r = normalize(cross(vec3(0.0, 1.0, 0.0), n)), u = cross(n, r); float a = c.y + spin * age;
	vec2 q = UV * 2.0 - 1.0; vec2 o = vec2(q.x * cos(a) - q.y * sin(a), q.x * sin(a) + q.y * cos(a)) * sz * .5; v_a = b.z * min(1.0, age / .05) * (1.0 - t) * (1.0 - t) * clamp((dist - sz * .35) / (sz * .8), 0.0, 1.0); if (t >= 1.0 || age < 0.0 || life <= 0.0) { sz = 0.0; o = vec2(0.0); p = vec3(0.0, -1e4, 0.0); }
	VERTEX = p + r * o.x - u * o.y; v_wp = VERTEX; v_kind = clamp(kind, 0.0, 1.0); float qd = floor(seed * 3.99); v_uv = UV * .5 + vec2(mod(qd, 2.0), floor(qd * .5)) * .5; NORMAL = vec3(0.0, 1.0, 0.0);
	v_light = ambient(vec3(0.0, 1.0, 0.0), p, .6) * .8 + vec3(1.0, .605, .27) * 13.0 / PI * .30 * mix(.12, 1.0, texture(g_light, stage_uv(p)).g);
}
void fragment() {
	vec4 t = texture(tex, v_uv); vec3 c = mix(vec3(.52, .39, .25), vec3(.75, .76, .78), v_kind) * t.r; float z = texture(depth_tex, SCREEN_UV).r; vec4 vp = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0); float gap = VERTEX.z - vp.z / vp.w;
	ALBEDO = c * v_light + c * .22; ALPHA = t.a * v_a * clamp(gap / .70, 0.0, 1.0); FOG = ue_fog(v_wp, CAMERA_POSITION_WORLD);
}
