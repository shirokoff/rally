shader_type spatial;
render_mode cull_disabled, unshaded;
uniform sampler2D tex_d : source_color, filter_linear_mipmap;
void fragment() { if (texture(tex_d, UV).a < .38) discard; ALBEDO = vec3(0.0); }
