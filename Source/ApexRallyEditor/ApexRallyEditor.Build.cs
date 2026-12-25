using UnrealBuildTool;

public class ApexRallyEditor : ModuleRules
{
	public ApexRallyEditor(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "UnrealEd", "Landscape", "ApexRally", "Json", "MeshDescription", "StaticMeshDescription", "PhysicsCore" });
	}
}
