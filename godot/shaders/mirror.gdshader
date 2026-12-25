shader_type spatial;
render_mode unshaded;
uniform sampler2D tex : filter_linear; uniform float gain = 72.0; varying vec3 v_lp;
void vertex() { v_lp = VERTEX * 100.0; }
void fragment() { ALBEDO = texture(tex, vec2((v_lp.z + 30.5) / 19.6 + .5, .5 - (v_lp.y - 127.8) / 6.2)).rgb * gain; }
