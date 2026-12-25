# Tools/cmd.sh -run=pythonscript -script=Tools/trim_terrain.py -AllowCommandletRendering : lighter terrain mesh in the saved level
import unreal as U, os
L = U.get_editor_subsystem(U.LevelEditorSubsystem); assert L.load_level('/Game/Maps/RidgeClimb')
for e in os.environ.get('RALLY_TRIM', '1.5').split(','): U.RallyBuild.trim_terrain(float(e))
if os.environ.get('RALLY_SAVE'): U.log('BUILD saved %s' % L.save_current_level())
