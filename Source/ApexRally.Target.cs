using UnrealBuildTool;

public class ApexRallyTarget : TargetRules
{
	public ApexRallyTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
		ExtraModuleNames.Add("ApexRally");
	}
}
