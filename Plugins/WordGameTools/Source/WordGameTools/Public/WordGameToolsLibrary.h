#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "WordGameToolsLibrary.generated.h"

class UWidget;
class UWidgetBlueprint;
class UBlueprint;
class UEdGraphNode;

/**
 * Editor helpers callable from Python as unreal.WordGameToolsLibrary.*
 * Graph / node arguments are names: graph names as in My Blueprint (EventGraph, MovePlayer, OnKeyDown...),
 * node names as returned by the Add* functions or DescribeGraph (e.g. K2Node_CallFunction_3).
 * Pin names are internal names (execute, then, else, Condition, ReturnValue, self, or parameter names);
 * a pin's display name is accepted too.
 * Type strings: bool, int, float, string, text, name, vector2d, or an object class path such as
 * /Script/UMG.TextBlock (prefix "class:" for a class reference).
 */
UCLASS()
class WORDGAMETOOLS_API UWordGameToolsLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	// ---------- Widget tree ----------
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Widgets")
	static UWidget* AddWidget(UWidgetBlueprint* Blueprint, TSubclassOf<UWidget> WidgetClass, FName Name, FName ParentName);

	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Widgets")
	static UWidget* FindWidget(UWidgetBlueprint* Blueprint, FName Name);

	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Widgets")
	static TArray<UWidget*> GetAllWidgets(UWidgetBlueprint* Blueprint);

	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Widgets")
	static UWidget* GetRootWidget(UWidgetBlueprint* Blueprint);

	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Widgets")
	static bool RemoveWidget(UWidgetBlueprint* Blueprint, FName Name);

	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Widgets")
	static bool RenameWidget(UWidgetBlueprint* Blueprint, FName OldName, FName NewName);

	/** Move a widget to a new parent panel (and index, -1 = end). */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Widgets")
	static bool ReparentWidget(UWidgetBlueprint* Blueprint, FName Name, FName NewParentName, int32 Index);

	/** Call after editing widget/slot properties so the designer and compiler pick them up. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Widgets")
	static void MarkModified(UBlueprint* Blueprint, bool bStructural);

	/** Render a fresh instance of the widget blueprint to a PNG file (no PIE needed). */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Widgets")
	static bool RenderWidgetToPNG(UWidgetBlueprint* Blueprint, const FString& FilePath, int32 Width = 1920, int32 Height = 1080);

	// ---------- Variables / graphs ----------
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Graph")
	static bool AddMemberVariable(UBlueprint* Blueprint, FName Name, const FString& Type, const FString& DefaultValue);

	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Graph")
	static TArray<FString> ListGraphs(UBlueprint* Blueprint);

	/** Readable dump of every node, pin, default and link in a graph. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Graph")
	static FString DescribeGraph(UBlueprint* Blueprint, FName GraphName);

	/** Copy-paste text (T3D) of every node in a graph. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Graph")
	static FString ExportGraphText(UBlueprint* Blueprint, FName GraphName);

	/** Paste T3D node text into a graph. Returns the new node names. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Graph")
	static TArray<FString> ImportNodesText(UBlueprint* Blueprint, FName GraphName, const FString& Text, FVector2D Offset);

	/** New user function graph. Returns graph name ("" on failure). */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Graph")
	static FString AddFunctionGraph(UBlueprint* Blueprint, FName FunctionName);

	/** Override a parent-class function as a function graph (e.g. OnKeyDown, OnMouseButtonDown). */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Graph")
	static FString AddFunctionOverride(UBlueprint* Blueprint, FName FunctionName);

	/** Add an input (bOutput=false) or output (bOutput=true) parameter to a user function. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Graph")
	static bool AddFunctionParam(UBlueprint* Blueprint, FName FunctionName, FName ParamName, const FString& Type, bool bOutput);

	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Graph")
	static bool RemoveGraph(UBlueprint* Blueprint, FName GraphName);

	/** Entry / result node names of a function graph ("" if absent). */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Graph")
	static FString GetFunctionEntryNode(UBlueprint* Blueprint, FName GraphName);

	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Graph")
	static FString GetFunctionResultNode(UBlueprint* Blueprint, FName GraphName, bool bCreate);

	// ---------- Nodes ----------
	/** Function call node. Class may be None for a function of this blueprint itself. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Nodes")
	static FString AddCallFunctionNode(UBlueprint* Blueprint, FName GraphName, UClass* FunctionClass, FName FunctionName, FVector2D Position);

	/** Standard macro instance, e.g. ForEachLoop, ForEachLoopWithBreak, DoOnce. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Nodes")
	static FString AddMacroNode(UBlueprint* Blueprint, FName GraphName, FName MacroName, FVector2D Position);

	/** Cast node: set target class and purity (pure = no exec pins). */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Nodes")
	static bool SetupCastNode(UBlueprint* Blueprint, FName GraphName, const FString& NodeName, UClass* TargetClass, bool bPure);

	/** "+ Add pin" on Make Array, Append, AND, Sequence... */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Nodes")
	static bool AddNodeInputPin(UBlueprint* Blueprint, FName GraphName, const FString& NodeName);

	/** Default value of a member variable, in export-text form, e.g. (("a","b"),("c","d")) for a map. Compile afterwards. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Graph")
	static bool SetMemberVariableDefault(UBlueprint* Blueprint, FName Name, const FString& DefaultValue);

	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Graph")
	static bool SetVariableInstanceEditable(UBlueprint* Blueprint, FName Name, bool bEditable);

	/** Set any property (e.g. on a class default object) from export text. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Misc")
	static bool SetObjectPropertyFromString(UObject* Object, FName PropertyName, const FString& Value);

	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Nodes")
	static FString AddVariableNode(UBlueprint* Blueprint, FName GraphName, FName VariableName, bool bSetter, FVector2D Position);

	/** Bound widget event, e.g. (Btn_Start, OnClicked). The widget must be a variable and the BP compiled. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Nodes")
	static FString AddWidgetEventNode(UWidgetBlueprint* Blueprint, FName GraphName, FName WidgetName, FName DelegateName, FVector2D Position);

	/** Event override node in an event graph, e.g. ReceiveBeginPlay, Construct. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Nodes")
	static FString AddEventNode(UBlueprint* Blueprint, FName GraphName, FName EventName, FVector2D Position);

	/** Any node class with no setup, e.g. /Script/BlueprintGraph.K2Node_IfThenElse, K2Node_ExecutionSequence, K2Node_CreateWidget. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Nodes")
	static FString AddNodeOfClass(UBlueprint* Blueprint, FName GraphName, UClass* NodeClass, FVector2D Position);

	/** Value as typed in the pin box; object/class pins take an asset path (a Blueprint path gives its generated class). */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Nodes")
	static bool SetPinDefault(UBlueprint* Blueprint, FName GraphName, const FString& NodeName, FName PinName, const FString& Value);

	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Nodes")
	static bool ConnectPins(UBlueprint* Blueprint, FName GraphName, const FString& NodeA, FName PinA, const FString& NodeB, FName PinB);

	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Nodes")
	static bool BreakPinLinks(UBlueprint* Blueprint, FName GraphName, const FString& NodeName, FName PinName);

	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Nodes")
	static bool RemoveNode(UBlueprint* Blueprint, FName GraphName, const FString& NodeName);

	/** Re-allocate pins (after changing a class pin etc). */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Nodes")
	static bool ReconstructNode(UBlueprint* Blueprint, FName GraphName, const FString& NodeName);

	// ---------- Misc ----------
	/** Compile and return "OK" or the error/warning messages. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Misc")
	static FString CompileBlueprint(UBlueprint* Blueprint);

	/** The persistent level's Level Blueprint of the open editor world. */
	UFUNCTION(BlueprintCallable, Category = "WordGameTools|Misc")
	static UBlueprint* GetLevelBlueprint();
};
