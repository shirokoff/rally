// light() for Unreal's two-sided foliage: light wraps round and shines through
void light() {
	float at = ATTENUATION; if (LIGHT_IS_DIRECTIONAL) at *= v_bake;
	vec3 e = LIGHT_COLOR / PI * at; float ndl = dot(NORMAL, LIGHT); float nl = clamp(ndl, 0.0, 1.0);
	DIFFUSE_LIGHT += e * nl / PI;
	float wrap = clamp((-ndl + .5) / 2.25, 0.0, 1.0); float sc = d_ggx(.1296, clamp(-dot(VIEW, LIGHT), 0.0, 1.0));
	SPECULAR_LIGHT += e * wrap * sc * BACKLIGHT;
	SPECULAR_LIGHT += e * ue_spec(NORMAL, VIEW, LIGHT, ROUGHNESS, vec3(.08 * SPECULAR_AMOUNT));
}
