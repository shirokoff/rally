extends SceneTree
func _init():
	Stage.load_all()
	for q in [[327.2,366.4],[621.5,-136.5],[-16.8,-163.9],[675.1,386.7],[-57.0,-533.3],[268.5,725.2]]:
		var best := 0.0; var bd := 1e9
		for i in 6400: var p := Stage.point_at(i); var e := Vector2(p.x - q[0], p.y - q[1]).length(); if e < bd: bd = e; best = i
		var c := best - 13.0; var a := Stage.point_at(c); var b := Stage.point_at(best); print("P %.0f %.1f off %.1f" % [c, rad_to_deg(atan2(q[1] - a.y, q[0] - a.x)), bd])
	quit()
