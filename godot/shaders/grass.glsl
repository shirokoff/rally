#[compute]
#version 450
// grows ground cover around the camera from the painted ground layers: same densities per square metre as the Unreal grass types
layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0) uniform sampler2D height_map;
layout(set = 0, binding = 1, std140) uniform Frame { vec4 planes[6]; vec4 cam; vec4 mirror[6]; };
layout(set = 0, binding = 2, std430) writeonly buffer Out { float dst[]; };
layout(set = 0, binding = 3, std430) buffer Cmd { uint cmd[]; };
layout(set = 0, binding = 4) uniform sampler2D weights;
layout(set = 0, binding = 5) uniform sampler2D normals;
layout(push_constant) uniform P { vec4 dens; vec4 range; vec4 size; uint cap; uint kind; float space; float zmin; float zspan; float cull; float full; float pad; } p;      // dens: share on grass, dirt, forest; range: near, far, share kept near and far; size: least, most, radius
uint pcg(uint v) { uint s = v * 747796405u + 2891336453u; uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }
float rnd(inout uint s) { s = pcg(s); return float(s >> 8u) / 16777216.0; }
void main() {
	ivec2 size_ = ivec2(gl_NumWorkGroups.xy * 8u); ivec2 cell = ivec2(floor(cam.xz / p.space)) - size_ / 2 + ivec2(gl_GlobalInvocationID.xy); uint s = pcg(uint(cell.x + 40000) + pcg(uint(cell.y + 40000) * 7u + p.kind * 131u)); vec2 q = (vec2(cell) + vec2(rnd(s), rnd(s))) * p.space;
	float keep = rnd(s), yaw = rnd(s) * 6.2831853, sz = mix(p.size.x, p.size.y, rnd(s)), jit = rnd(s), thin = rnd(s); vec2 d2 = q - cam.xz; float dh = length(d2); if (dh > p.cull) return;
	vec2 uv = (q + 1512.0) / 3024.0; if (any(lessThan(uv, vec2(.001))) || any(greaterThan(uv, vec2(.999)))) return; vec4 w = textureLod(weights, uv, 0.0); float forest = max(1.0 - dot(w, vec4(1.0)), 0.0); if (keep >= w.r * p.dens.x + w.b * p.dens.y + forest * p.dens.z) return;
	vec2 f = (q + 1512.0) / .75; ivec2 ij = ivec2(f); f -= vec2(ij); float A = texelFetch(height_map, ij, 0).r, D = texelFetch(height_map, ij + 1, 0).r; float h = f.x > f.y ? mix(mix(A, texelFetch(height_map, ij + ivec2(1, 0), 0).r, f.x), 0.0, 0.0) + (D - texelFetch(height_map, ij + ivec2(1, 0), 0).r) * f.y : A + (D - texelFetch(height_map, ij + ivec2(0, 1), 0).r) * f.x + (texelFetch(height_map, ij + ivec2(0, 1), 0).r - A) * f.y;
	vec3 pos = vec3(q.x, p.zmin + h * p.zspan, q.y); float d = distance(pos, cam.xyz); float dj = d * (.88 + .24 * jit); if (dj < p.range.x || dj >= p.range.y) return;
	float share = mix(p.range.z, p.range.w, clamp((dj - p.range.x) / (p.range.y - p.range.x), 0.0, 1.0)); if (thin > share) return; sz *= min(inversesqrt(share), 1.75);
	float r = p.size.z * sz; for (int k = 0; k < 6; ++k) if (dot(planes[k].xyz, pos) - planes[k].w > r) return;
	sz *= 1.0 - smoothstep(p.cull * .70, p.cull, d + jit * p.cull * .12); if (sz < .05) return;
	uint n = atomicAdd(cmd[1], 1u); if (n >= p.cap) { atomicAdd(cmd[1], uint(-1)); return; }
	vec2 g = textureLod(normals, uv, 0.0).rg * 2.0 - 1.0; vec3 up = vec3(g.x, sqrt(max(1.0 - dot(g, g), .01)), g.y); vec3 fx = normalize(cross(up, vec3(-sin(yaw), 0.0, cos(yaw)))), fz = cross(fx, up); uint o = n * 12u;
	dst[o] = fx.x * sz; dst[o + 1u] = up.x * sz; dst[o + 2u] = fz.x * sz; dst[o + 3u] = pos.x; dst[o + 4u] = fx.y * sz; dst[o + 5u] = up.y * sz; dst[o + 6u] = fz.y * sz; dst[o + 7u] = pos.y; dst[o + 8u] = fx.z * sz; dst[o + 9u] = up.z * sz; dst[o + 10u] = fz.z * sz; dst[o + 11u] = pos.z;
}
