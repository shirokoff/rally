using UnrealBuildTool;

public class ApexRally : ModuleRules
{
	public ApexRally(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "RHI", "InputCore", "PhysicsCore", "Chaos", "ProceduralMeshComponent", "AudioMixer", "Json", "Slate", "SlateCore", "UMG", "Landscape" });
		RuntimeDependencies.Add("$(ProjectDir)/Content/StageData/...", StagedFileType.NonUFS);
	}
}
