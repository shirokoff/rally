#[compute]
#version 450
// Unreal's eye adaptation: brightness of the middle of the picture's range, kept between two limits and followed gradually. The result stays on the graphics card.
layout(local_size_x = 1) in;
layout(set = 0, binding = 0) uniform sampler2D small;
layout(set = 0, binding = 1, r32f) uniform image2D state;
layout(push_constant) uniform P { float dt; float lo; float hi; float jump; } p;
void main() {
	uint bins[64]; for (int i = 0; i < 64; ++i) bins[i] = 0u;
	for (int y = 0; y < 36; ++y) for (int x = 0; x < 64; ++x) bins[int(clamp((texelFetch(small, ivec2(x, y), 0).r + 12.0) * 2.9, 0.0, 63.0))]++;      // log2 of the brightness, -12 .. 10
	float skip = 2304.0 * .10, left = 2304.0 * .80, s = 0.0;
	for (int i = 0; i < 64; ++i) { float n = float(bins[i]); float a = min(n, skip); skip -= a; n -= a; n = min(n, left); left -= n; s += n * ((float(i) + .5) / 2.9 - 12.0); }
	float want = -clamp(s / (2304.0 * .80) + 2.474 - .263, p.lo, p.hi) - .263, old = imageLoad(state, ivec2(0)).r;      // the engine's EV100 scale: white = 1.2 x 2^EV, middle grey = .18 of it
	float v = p.jump > .5 || isnan(old) ? want : old + clamp(want - old, -p.dt * 2.5, p.dt * 1.6); imageStore(state, ivec2(0), vec4(v, 0.0, 0.0, 1.0));
}
