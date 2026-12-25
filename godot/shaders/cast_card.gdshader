shader_type spatial;
render_mode cull_disabled, unshaded, world_vertex_coords;
// shadow of a distant tree: its picture card turned to the sun
uniform sampler2D tex_d : source_color, filter_linear_mipmap, repeat_disable; uniform float half_w = 3.2; varying flat float v_cell;
const vec3 SUN = vec3(.8910, 0.0, .4540);
void vertex() { vec3 ax = MODEL_MATRIX[0].xyz, ay = MODEL_MATRIX[2].xyz; float y = (UV.x - .5) * 2.0 * half_w; VERTEX += vec3(SUN.z, 0.0, -SUN.x) * y * length(ay) - ay * y; float v = floor(atan(dot(SUN, ay), dot(SUN, ax)) / TAU * 8.0 + .5); v_cell = v - 8.0 * floor(v / 8.0); }
void fragment() { if (texture(tex_d, vec2((v_cell + clamp(UV.x, .002, .998)) / 8.0, UV.y)).a < .42) discard; ALBEDO = vec3(0.0); }
