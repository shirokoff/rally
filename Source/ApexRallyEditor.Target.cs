using UnrealBuildTool;

public class ApexRallyEditorTarget : TargetRules
{
	public ApexRallyEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
		ExtraModuleNames.Add("ApexRally");
		ExtraModuleNames.Add("ApexRallyEditor");
	}
}
