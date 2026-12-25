// what every fragment() needs around its own colours
vec3 unpack_dx(vec4 t) { vec2 n = t.rg * 2.0 - 1.0; return vec3(n, sqrt(max(1.0 - dot(n, n), 0.0))); }      // green points along +v
float hand_over(float depth, vec3 wp, float above) { return baked_sun(wp, above, smoothstep(.68, .92, depth / g_shadow_end)); }
#define LEAF(above) { COMMON(above) IRRADIANCE.rgb += ambient((INV_VIEW_MATRIX * vec4(-NORMAL, 0.0)).xyz, v_wp, above) * BACKLIGHT / max(ALBEDO, vec3(1e-3)); }      // sky light also comes through from behind
#define COMMON(above) { v_bake = hand_over(-VERTEX.z, v_wp, above); IRRADIANCE = vec4(ambient((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz, v_wp, above), 1.0); float open_ = car_open(v_wp, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y); IRRADIANCE.rgb *= open_; AO = min(AO, open_); FOG = ue_fog(v_wp, CAMERA_POSITION_WORLD); }
