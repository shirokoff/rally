// light() for ordinary solid surfaces. LIGHT_COLOR already carries a factor of pi in Godot.
void light() {
	float at = ATTENUATION; if (LIGHT_IS_DIRECTIONAL) at *= v_bake;
	vec3 e = LIGHT_COLOR / PI * at; float nl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	DIFFUSE_LIGHT += e * nl / PI;
	SPECULAR_LIGHT += e * ue_spec(NORMAL, VIEW, LIGHT, ROUGHNESS, mix(vec3(.08 * SPECULAR_AMOUNT), ALBEDO, METALLIC));
}
