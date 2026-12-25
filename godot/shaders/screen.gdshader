shader_type spatial;
render_mode unshaded;
uniform sampler2D tex : source_color, filter_linear_mipmap; uniform float gain = 1.1; uniform bool mirror = false; varying vec3 v_lp;
void vertex() { v_lp = VERTEX * 100.0; }
void fragment() { vec2 uv = mirror ? vec2((v_lp.z + 30.5) / 19.6 + .5, .5 - (v_lp.y - 127.8) / 6.2) : UV; ALBEDO = texture(tex, uv).rgb * gain; }
