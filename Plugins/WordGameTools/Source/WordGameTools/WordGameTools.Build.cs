using UnrealBuildTool;

public class WordGameTools : ModuleRules
{
	public WordGameTools(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core", "CoreUObject", "Engine", "UMG"
		});

		PrivateDependencyModuleNames.AddRange(new string[]
		{
			"Slate", "SlateCore", "UnrealEd", "UMGEditor",
			"BlueprintGraph", "Kismet", "KismetCompiler", "RenderCore"
		});
	}
}
