#[compute]
#version 450
// copies the instances that matter for one detail level into the list the renderer draws
layout(local_size_x = 64) in;
layout(set = 0, binding = 0, std430) readonly buffer Src { vec4 src[]; };            // position + scale, rotation
layout(set = 0, binding = 1, std140) uniform Frame { vec4 planes[6]; vec4 cam; vec4 mirror[6]; };
layout(set = 0, binding = 2, std430) writeonly buffer Out { float dst[]; };
layout(set = 0, binding = 3, std430) buffer Cmd { uint cmd[]; };                     // five numbers per surface, the second is the instance count
layout(push_constant) uniform P { float near_; float far_; float mid; float radius; uint count; uint cap; uint surfaces; uint mode; } p;      // mode: 1 frustum, 2 shrink at the far end
void main() {
	uint i = gl_GlobalInvocationID.x; if (i >= p.count) return; vec4 a = src[i * 2u], q = src[i * 2u + 1u]; float s = a.w;
	vec3 up = vec3(2.0 * (q.x * q.y - q.w * q.z), 1.0 - 2.0 * (q.x * q.x + q.z * q.z), 2.0 * (q.y * q.z + q.w * q.x)); vec3 c = a.xyz + up * p.mid * s; float d0 = distance(c, cam.xyz), d = d0 * mod(cam.w, 16.0); if (d < p.near_ || (p.far_ > 2500.0 ? d0 : d) >= p.far_) return;
	if ((p.mode & 1u) != 0u) { float r = p.radius * s; bool a_ = true, b_ = cam.w > 8.0; for (int k = 0; k < 6; ++k) { if (dot(planes[k].xyz, c) - planes[k].w > r) a_ = false; if (dot(mirror[k].xyz, c) - mirror[k].w > r) b_ = false; } if (!a_ && !b_) return; }
	if ((p.mode & 2u) != 0u) { s *= 1.0 - smoothstep(p.far_ * .85, p.far_, d); }
	uint n = atomicAdd(cmd[1], 1u); if (n >= p.cap) { atomicAdd(cmd[1], uint(-1)); return; } for (uint k = 1u; k < p.surfaces; ++k) atomicAdd(cmd[k * 5u + 1u], 1u);
	float x2 = q.x * 2.0, y2 = q.y * 2.0, z2 = q.z * 2.0, xx = q.x * x2, yy = q.y * y2, zz = q.z * z2, xy = q.x * y2, xz = q.x * z2, yz = q.y * z2, wx = q.w * x2, wy = q.w * y2, wz = q.w * z2; uint o = n * 12u;
	dst[o] = (1.0 - yy - zz) * s; dst[o + 1u] = (xy - wz) * s; dst[o + 2u] = (xz + wy) * s; dst[o + 3u] = a.x; dst[o + 4u] = (xy + wz) * s; dst[o + 5u] = (1.0 - xx - zz) * s; dst[o + 6u] = (yz - wx) * s; dst[o + 7u] = a.y; dst[o + 8u] = (xz - wy) * s; dst[o + 9u] = (yz + wx) * s; dst[o + 10u] = (1.0 - xx - yy) * s; dst[o + 11u] = a.z;
}
