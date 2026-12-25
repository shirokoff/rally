shader_type spatial;
render_mode world_vertex_coords;
#include "world.gdshaderinc"
#include "frag.gdshaderinc"
uniform sampler2D height_map : filter_nearest, repeat_disable;
uniform sampler2D weights : filter_linear_mipmap, repeat_disable;
uniform sampler2D normals : filter_linear_mipmap, repeat_disable;
uniform sampler2D ground_d : source_color, filter_linear_mipmap_anisotropic; uniform sampler2D ground_n : filter_linear_mipmap_anisotropic;
uniform sampler2D rock_d : source_color, filter_linear_mipmap_anisotropic; uniform sampler2D rock_n : filter_linear_mipmap_anisotropic;
uniform sampler2D dirt_d : source_color, filter_linear_mipmap_anisotropic; uniform sampler2D dirt_n : filter_linear_mipmap_anisotropic;
uniform vec2 zrange; uniform float cell = .75; uniform int samples = 4033;
void vertex() {
	float step_ = length(MODEL_MATRIX[0].xyz); vec2 ij = clamp(round((VERTEX.xz + HALF_M) / cell), vec2(0.0), vec2(float(samples - 1)));
	float h = zrange.x + texelFetch(height_map, ivec2(ij), 0).r * (zrange.y - zrange.x);
	if (step_ > cell * 1.5) h -= textureLod(weights, stage_uv(VERTEX), 2.0).a * step_ * .22;      // coarse pieces stay under the road
	VERTEX = vec3(ij.x * cell - HALF_M, h - COLOR.r * step_ * 1.2, ij.y * cell - HALF_M); NORMAL = vec3(0.0, 1.0, 0.0); v_wp = VERTEX;
}
float wt(float w, float n) { return clamp(w * 1.6 + (n - .55) * w * (1.0 - w) * 5.0, 0.0, 1.0); }
void fragment() {
	vec2 p = v_wp.xz; vec2 uv = stage_uv(v_wp); vec4 w = texture(weights, uv); vec2 nz = texture(g_noise, p / 61.0).rg; float nz2 = texture(g_noise, p / 9.3).g;
	float wg = wt(w.r, nz2), wr = wt(w.g, nz2), wd = wt(w.b, nz2), wo = wt(w.a, nz2);
	vec4 a = texture(ground_d, p / 3.1), b = texture(ground_d, p / 2.6), c = texture(rock_d, p / 4.2), d = texture(dirt_d, p / 2.6), e = texture(dirt_d, p / 2.4);
	vec3 col = mix(a.rgb * vec3(.36, .37, .22), b.rgb * vec3(.33, .41, .17), wg); col = mix(col, c.rgb * vec3(.52, .51, .45), wr); col = mix(col, d.rgb * vec3(1.10, 1.06, .92), wd); col = mix(col, e.rgb * vec3(1.1, 1.05, .95), wo);
	float ro = mix(mix(mix(a.a, b.a, wg), c.a, wr), .9, max(wd, wo));
	vec3 n = mix(unpack_dx(texture(ground_n, p / 3.1)), unpack_dx(texture(ground_n, p / 2.6)), wg); n = mix(n, unpack_dx(texture(rock_n, p / 4.2)), wr); n = mix(n, unpack_dx(texture(dirt_n, p / 2.5)), max(wd, wo));
	float au = clamp((nz.r - .52) * 3.2, 0.0, 1.0); col *= mix(vec3(1.0), vec3(1.25, .92, .52), au * .55); col *= mix(.68, 1.22, nz.g); float far = clamp((-VERTEX.z - 60.0) / 160.0, 0.0, 1.0); col *= mix(vec3(1.0), vec3(.50, .66, .52), far);
	vec2 g = texture(normals, uv).rg * 2.0 - 1.0; vec3 n0 = vec3(g.x, sqrt(max(1.0 - dot(g, g), .01)), g.y); vec3 t = normalize(vec3(n0.y, -n0.x, 0.0)), bt = cross(t, n0); bt *= sign(bt.z);
	NORMAL = normalize((VIEW_MATRIX * vec4(t * n.x + bt * n.y + n0 * n.z, 0.0)).xyz); ALBEDO = col; ROUGHNESS = mix(.72, 1.0, ro); SPECULAR = .25; COMMON(0.0)
}
#include "lit.gdshaderinc"
