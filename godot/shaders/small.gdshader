shader_type canvas_item;
render_mode unshaded, blend_disabled;
// a tiny blurred copy of the picture's brightness, for the exposure and the local contrast
uniform sampler2D view : filter_linear, repeat_disable;
void fragment() { float s = 0.0; for (int y = -3; y <= 3; ++y) for (int x = -3; x <= 3; ++x) s += log2(max(dot(texture(view, UV + vec2(float(x), float(y)) * vec2(.0078, .0139) * .75).rgb * 128.0, vec3(.2126, .7152, .0722)), 1e-4)); COLOR = vec4(s / 49.0, 0.0, 0.0, 1.0); }
