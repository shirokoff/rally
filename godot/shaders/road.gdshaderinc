// textures, stone relief and puddle mask shared by the road and the water lying on it
uniform sampler2D loose_d : source_color, filter_linear_mipmap_anisotropic; uniform sampler2D loose_n : filter_linear_mipmap_anisotropic;
uniform sampler2D line_d : source_color, filter_linear_mipmap_anisotropic; uniform sampler2D line_n : filter_linear_mipmap_anisotropic;
// stone relief: march the view ray through the height map, then a short march towards the sun for the shadow each stone throws
vec3 relief(vec2 uv, vec3 v, float dp, float dist) {
	float fade = clamp(1.25 - dist / 24.0, 0.0, 1.0); if (fade <= 0.0) return vec3(uv, 1.0);
	float mip = max(0.0, log2(max(dist * 100.0, 1.0) * .0070)); dp *= fade; vec2 d = -v.xz / max(v.y, .16) * dp; float pt = 0.0, ph = 1.0, t = 0.0, h = 1.0;
	for (int i = 1; i <= 12; ++i) { t = float(i) / 12.0; h = textureLod(loose_d, uv + d * t, mip).a; if (h >= 1.0 - t) break; pt = t; ph = h; }
	float a = h - (1.0 - t), b = (1.0 - pt) - ph; t = mix(pt, t, clamp(b / max(a + b, 1e-4), 0.0, 1.0)); vec2 u = uv + d * t; float hh = 1.0 - t, oc = 0.0; vec2 s = vec2(2.914394, 1.484958) * dp;
	for (int j = 1; j <= 5; ++j) { float q = float(j) * .075; oc = max(oc, (textureLod(loose_d, u + s * q, mip).a - hh - q) * (1.15 - float(j) * .12)); }
	return vec3(u, 1.0 - clamp(oc * 5.0, 0.0, 1.0) * fade);
}
float puddle_level(float g, float nz, float hgt) { return g + nz * .5 - hgt * .22; }
