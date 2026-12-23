#include "WordGameToolsLibrary.h"

#include "WidgetBlueprint.h"
#include "Blueprint/WidgetTree.h"
#include "Blueprint/UserWidget.h"
#include "Components/Widget.h"
#include "Components/PanelWidget.h"

#include "EdGraph/EdGraph.h"
#include "EdGraph/EdGraphNode.h"
#include "EdGraph/EdGraphPin.h"
#include "EdGraphUtilities.h"
#include "EdGraphSchema_K2.h"
#include "K2Node_CallFunction.h"
#include "K2Node_CallArrayFunction.h"
#include "K2Node_MacroInstance.h"
#include "K2Node_DynamicCast.h"
#include "K2Node_AddPinInterface.h"
#include "K2Node_VariableGet.h"
#include "K2Node_VariableSet.h"
#include "K2Node_ComponentBoundEvent.h"
#include "K2Node_Event.h"
#include "K2Node_FunctionEntry.h"
#include "K2Node_FunctionResult.h"

#include "Kismet2/BlueprintEditorUtils.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "Kismet2/CompilerResultsLog.h"
#include "Logging/TokenizedMessage.h"

#include "Editor.h"
#include "Engine/World.h"
#include "Engine/Level.h"
#include "Engine/LevelScriptBlueprint.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Slate/WidgetRenderer.h"
#include "ImageUtils.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"
#include "UObject/Package.h"

namespace WordGameToolsPrivate
{
	static UEdGraph* FindGraph(UBlueprint* BP, FName GraphName)
	{
		if (!BP) return nullptr;
		TArray<UEdGraph*> All;
		BP->GetAllGraphs(All);
		for (UEdGraph* G : All)
		{
			if (G && G->GetFName() == GraphName) return G;
		}
		return nullptr;
	}

	static UEdGraphNode* FindNode(UEdGraph* G, const FString& NodeName)
	{
		if (!G) return nullptr;
		for (UEdGraphNode* N : G->Nodes)
		{
			if (N && N->GetName() == NodeName) return N;
		}
		return nullptr;
	}

	static UEdGraphPin* FindPinOn(UEdGraphNode* N, FName PinName)
	{
		if (!N) return nullptr;
		if (UEdGraphPin* P = N->FindPin(PinName)) return P;
		const FString S = PinName.ToString();
		for (UEdGraphPin* P : N->Pins)
		{
			if (P && (P->PinName.ToString().Equals(S, ESearchCase::IgnoreCase) ||
			          P->GetDisplayName().ToString().Equals(S, ESearchCase::IgnoreCase)))
			{
				return P;
			}
		}
		return nullptr;
	}

	static FString NormalizeObjectPath(const FString& In)
	{
		FString Path = In.TrimStartAndEnd();
		if (Path.StartsWith(TEXT("/")) && !Path.Contains(TEXT(".")))
		{
			Path += TEXT(".") + FPaths::GetBaseFilename(Path);
		}
		return Path;
	}

	static UClass* LoadClassOrBlueprintClass(const FString& In)
	{
		const FString Path = NormalizeObjectPath(In);
		if (UClass* C = LoadObject<UClass>(nullptr, *Path)) return C;
		if (UBlueprint* B = LoadObject<UBlueprint>(nullptr, *Path)) return B->GeneratedClass;
		return nullptr;
	}

	static bool ParsePinType(const FString& In, FEdGraphPinType& Out)
	{
		Out = FEdGraphPinType();
		FString T = In.TrimStartAndEnd();
		if (T.StartsWith(TEXT("map:"), ESearchCase::IgnoreCase))
		{
			// map:<keytype>:<valuetype>  (value type may itself contain ':' e.g. class paths)
			FString Rest = T.Mid(4), KeyStr, ValStr;
			if (!Rest.Split(TEXT(":"), &KeyStr, &ValStr)) return false;
			FEdGraphPinType ValType;
			if (!ParsePinType(KeyStr, Out) || !ParsePinType(ValStr, ValType)) return false;
			Out.ContainerType = EPinContainerType::Map;
			Out.PinValueType = FEdGraphTerminalType::FromPinType(ValType);
			return true;
		}
		if (T.StartsWith(TEXT("array:"), ESearchCase::IgnoreCase))
		{
			if (!ParsePinType(T.Mid(6), Out)) return false;
			Out.ContainerType = EPinContainerType::Array;
			return true;
		}
		const FString L = T.ToLower();
		if (L == TEXT("bool") || L == TEXT("boolean")) { Out.PinCategory = UEdGraphSchema_K2::PC_Boolean; return true; }
		if (L == TEXT("int") || L == TEXT("integer")) { Out.PinCategory = UEdGraphSchema_K2::PC_Int; return true; }
		if (L == TEXT("float") || L == TEXT("double") || L == TEXT("real"))
		{
			Out.PinCategory = UEdGraphSchema_K2::PC_Real;
			Out.PinSubCategory = UEdGraphSchema_K2::PC_Double;
			return true;
		}
		if (L == TEXT("string")) { Out.PinCategory = UEdGraphSchema_K2::PC_String; return true; }
		if (L == TEXT("text")) { Out.PinCategory = UEdGraphSchema_K2::PC_Text; return true; }
		if (L == TEXT("name")) { Out.PinCategory = UEdGraphSchema_K2::PC_Name; return true; }
		if (L == TEXT("vector2d"))
		{
			Out.PinCategory = UEdGraphSchema_K2::PC_Struct;
			Out.PinSubCategoryObject = TBaseStructure<FVector2D>::Get();
			return true;
		}
		if (L == TEXT("linearcolor"))
		{
			Out.PinCategory = UEdGraphSchema_K2::PC_Struct;
			Out.PinSubCategoryObject = TBaseStructure<FLinearColor>::Get();
			return true;
		}
		bool bClass = false;
		FString Path = T;
		if (L.StartsWith(TEXT("class:"))) { bClass = true; Path = T.Mid(6); }
		else if (L.StartsWith(TEXT("object:"))) { Path = T.Mid(7); }
		UClass* C = LoadClassOrBlueprintClass(Path);
		if (!C) return false;
		Out.PinCategory = bClass ? UEdGraphSchema_K2::PC_Class : UEdGraphSchema_K2::PC_Object;
		Out.PinSubCategoryObject = C;
		return true;
	}

	static FString Place(UBlueprint* BP, UEdGraphNode* N, FVector2D Pos)
	{
		N->NodePosX = FMath::RoundToInt(Pos.X);
		N->NodePosY = FMath::RoundToInt(Pos.Y);
		FBlueprintEditorUtils::MarkBlueprintAsModified(BP);
		return N->GetName();
	}

	static UK2Node_FunctionEntry* FindEntry(UEdGraph* G)
	{
		if (!G) return nullptr;
		TArray<UK2Node_FunctionEntry*> Entries;
		G->GetNodesOfClass(Entries);
		return Entries.Num() ? Entries[0] : nullptr;
	}
}

using namespace WordGameToolsPrivate;

// ---------------- Widgets ----------------

UWidget* UWordGameToolsLibrary::AddWidget(UWidgetBlueprint* Blueprint, TSubclassOf<UWidget> WidgetClass, FName Name, FName ParentName)
{
	if (!Blueprint || !Blueprint->WidgetTree || !*WidgetClass || Name.IsNone()) return nullptr;
	UWidgetTree* Tree = Blueprint->WidgetTree;
	if (Tree->FindWidget(Name)) return nullptr;

	UPanelWidget* Parent = nullptr;
	if (!ParentName.IsNone())
	{
		Parent = Cast<UPanelWidget>(Tree->FindWidget(ParentName));
		if (!Parent) return nullptr;
	}
	else if (Tree->RootWidget)
	{
		return nullptr; // root already exists: a parent is required
	}

	Blueprint->Modify();
	Tree->Modify();
	UWidget* W = Tree->ConstructWidget<UWidget>(WidgetClass, Name);
	if (!W) return nullptr;
	W->SetFlags(RF_Transactional);
	W->bIsVariable = true;

	if (Parent)
	{
		Parent->Modify();
		Parent->AddChild(W);
	}
	else
	{
		Tree->RootWidget = W;
	}
	Blueprint->OnVariableAdded(W->GetFName());
	FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Blueprint);
	return W;
}

UWidget* UWordGameToolsLibrary::FindWidget(UWidgetBlueprint* Blueprint, FName Name)
{
	return (Blueprint && Blueprint->WidgetTree) ? Blueprint->WidgetTree->FindWidget(Name) : nullptr;
}

TArray<UWidget*> UWordGameToolsLibrary::GetAllWidgets(UWidgetBlueprint* Blueprint)
{
	TArray<UWidget*> Out;
	if (Blueprint && Blueprint->WidgetTree) Blueprint->WidgetTree->GetAllWidgets(Out);
	return Out;
}

UWidget* UWordGameToolsLibrary::GetRootWidget(UWidgetBlueprint* Blueprint)
{
	return (Blueprint && Blueprint->WidgetTree) ? Blueprint->WidgetTree->RootWidget : nullptr;
}

bool UWordGameToolsLibrary::RemoveWidget(UWidgetBlueprint* Blueprint, FName Name)
{
	if (!Blueprint || !Blueprint->WidgetTree) return false;
	UWidgetTree* Tree = Blueprint->WidgetTree;
	UWidget* W = Tree->FindWidget(Name);
	if (!W) return false;
	Blueprint->Modify();
	Tree->Modify();
	if (Tree->RootWidget == W)
	{
		Tree->RootWidget = nullptr;
	}
	else
	{
		Tree->RemoveWidget(W);
	}
	// Children of a removed panel go with it.
	TArray<UWidget*> Children;
	UWidgetTree::GetChildWidgets(W, Children);
	for (UWidget* C : Children)
	{
		Blueprint->OnVariableRemoved(C->GetFName());
		C->Rename(nullptr, GetTransientPackage(), REN_DontCreateRedirectors);
	}
	Blueprint->OnVariableRemoved(W->GetFName());
	W->Rename(nullptr, GetTransientPackage(), REN_DontCreateRedirectors);
	FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Blueprint);
	return true;
}

bool UWordGameToolsLibrary::RenameWidget(UWidgetBlueprint* Blueprint, FName OldName, FName NewName)
{
	if (!Blueprint || !Blueprint->WidgetTree || NewName.IsNone()) return false;
	UWidget* W = Blueprint->WidgetTree->FindWidget(OldName);
	if (!W || Blueprint->WidgetTree->FindWidget(NewName)) return false;
	Blueprint->Modify();
	W->Modify();
	if (!W->Rename(*NewName.ToString(), nullptr, REN_DontCreateRedirectors)) return false;
	Blueprint->OnVariableRenamed(OldName, NewName);
	FBlueprintEditorUtils::ReplaceVariableReferences(Blueprint, OldName, NewName);
	FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Blueprint);
	return true;
}

bool UWordGameToolsLibrary::ReparentWidget(UWidgetBlueprint* Blueprint, FName Name, FName NewParentName, int32 Index)
{
	if (!Blueprint || !Blueprint->WidgetTree) return false;
	UWidget* W = Blueprint->WidgetTree->FindWidget(Name);
	UPanelWidget* NewParent = Cast<UPanelWidget>(Blueprint->WidgetTree->FindWidget(NewParentName));
	if (!W || !NewParent || W == NewParent) return false;
	Blueprint->Modify();
	if (UPanelWidget* Old = W->GetParent())
	{
		Old->Modify();
		Old->RemoveChild(W);
	}
	NewParent->Modify();
	if (Index >= 0) NewParent->InsertChildAt(Index, W);
	else NewParent->AddChild(W);
	FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Blueprint);
	return true;
}

void UWordGameToolsLibrary::MarkModified(UBlueprint* Blueprint, bool bStructural)
{
	if (!Blueprint) return;
	Blueprint->Modify();
	if (bStructural) FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Blueprint);
	else FBlueprintEditorUtils::MarkBlueprintAsModified(Blueprint);
}

bool UWordGameToolsLibrary::RenderWidgetToPNG(UWidgetBlueprint* Blueprint, const FString& FilePath, int32 Width, int32 Height)
{
	if (!Blueprint || !Blueprint->GeneratedClass || !GEditor) return false;
	UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!World) return false;
	UUserWidget* Instance = CreateWidget<UUserWidget>(World, Blueprint->GeneratedClass.Get());
	if (!Instance) return false;

	TSharedRef<SWidget> Slate = Instance->TakeWidget();
	FWidgetRenderer Renderer(true, true);
	const FVector2D Size(Width, Height);
	Renderer.DrawWidget(Slate, Size); // first pass: layout + font cache
	UTextureRenderTarget2D* RT = Renderer.DrawWidget(Slate, Size);
	FlushRenderingCommands();
	if (!RT) return false;

	IFileManager::Get().MakeDirectory(*FPaths::GetPath(FilePath), true);
	TUniquePtr<FArchive> Ar(IFileManager::Get().CreateFileWriter(*FilePath));
	if (!Ar) return false;
	const bool bOk = FImageUtils::ExportRenderTarget2DAsPNG(RT, *Ar);
	Ar->Close();
	Instance->RemoveFromParent();
	return bOk;
}

// ---------------- Variables / graphs ----------------

bool UWordGameToolsLibrary::AddMemberVariable(UBlueprint* Blueprint, FName Name, const FString& Type, const FString& DefaultValue)
{
	FEdGraphPinType PinType;
	if (!Blueprint || !ParsePinType(Type, PinType)) return false;
	return FBlueprintEditorUtils::AddMemberVariable(Blueprint, Name, PinType, DefaultValue);
}

TArray<FString> UWordGameToolsLibrary::ListGraphs(UBlueprint* Blueprint)
{
	TArray<FString> Out;
	if (!Blueprint) return Out;
	for (UEdGraph* G : Blueprint->UbergraphPages) if (G) Out.Add(TEXT("event:") + G->GetName());
	for (UEdGraph* G : Blueprint->FunctionGraphs) if (G) Out.Add(TEXT("function:") + G->GetName());
	for (UEdGraph* G : Blueprint->MacroGraphs) if (G) Out.Add(TEXT("macro:") + G->GetName());
	return Out;
}

FString UWordGameToolsLibrary::DescribeGraph(UBlueprint* Blueprint, FName GraphName)
{
	UEdGraph* G = FindGraph(Blueprint, GraphName);
	if (!G) return TEXT("ERROR: graph not found");
	FString R;
	for (UEdGraphNode* N : G->Nodes)
	{
		if (!N) continue;
		R += FString::Printf(TEXT("[%s] %s (%d,%d)\n"), *N->GetName(),
			*N->GetNodeTitle(ENodeTitleType::ListView).ToString().Replace(TEXT("\n"), TEXT(" | ")),
			N->NodePosX, N->NodePosY);
		for (UEdGraphPin* P : N->Pins)
		{
			if (!P || P->bHidden) continue;
			FString Type = P->PinType.PinCategory.ToString();
			if (P->PinType.PinSubCategoryObject.IsValid()) Type += TEXT("/") + P->PinType.PinSubCategoryObject->GetName();
			if (P->PinType.IsArray()) Type = TEXT("array<") + Type + TEXT(">");
			if (P->PinType.IsMap()) Type = TEXT("map<") + Type + TEXT(">");
			R += FString::Printf(TEXT("    %s %s : %s"), P->Direction == EGPD_Input ? TEXT("<") : TEXT(">"), *P->PinName.ToString(), *Type);
			if (P->LinkedTo.Num() == 0)
			{
				FString Def = P->DefaultObject ? P->DefaultObject->GetPathName()
					: (!P->DefaultTextValue.IsEmpty() ? P->DefaultTextValue.ToString() : P->DefaultValue);
				if (!Def.IsEmpty()) R += TEXT(" = ") + Def;
			}
			for (UEdGraphPin* L : P->LinkedTo)
			{
				if (L && L->GetOwningNode())
					R += FString::Printf(TEXT(" -> %s.%s"), *L->GetOwningNode()->GetName(), *L->PinName.ToString());
			}
			R += TEXT("\n");
		}
	}
	return R;
}

FString UWordGameToolsLibrary::ExportGraphText(UBlueprint* Blueprint, FName GraphName)
{
	UEdGraph* G = FindGraph(Blueprint, GraphName);
	if (!G) return FString();
	TSet<UObject*> Set;
	for (UEdGraphNode* N : G->Nodes)
	{
		if (N && N->CanDuplicateNode())
		{
			N->PrepareForCopying();
			Set.Add(N);
		}
	}
	FString Out;
	FEdGraphUtilities::ExportNodesToText(Set, Out);
	return Out;
}

TArray<FString> UWordGameToolsLibrary::ImportNodesText(UBlueprint* Blueprint, FName GraphName, const FString& Text, FVector2D Offset)
{
	TArray<FString> Names;
	UEdGraph* G = FindGraph(Blueprint, GraphName);
	if (!G) return Names;
	G->Modify();
	TSet<UEdGraphNode*> Imported;
	FEdGraphUtilities::ImportNodesFromText(G, Text, Imported);
	for (UEdGraphNode* N : Imported)
	{
		if (!N) continue;
		N->CreateNewGuid();
		N->PostPasteNode();
		N->NodePosX += FMath::RoundToInt(Offset.X);
		N->NodePosY += FMath::RoundToInt(Offset.Y);
		Names.Add(N->GetName());
	}
	G->NotifyGraphChanged();
	FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Blueprint);
	return Names;
}

FString UWordGameToolsLibrary::AddFunctionGraph(UBlueprint* Blueprint, FName FunctionName)
{
	if (!Blueprint || FunctionName.IsNone() || FindGraph(Blueprint, FunctionName)) return FString();
	UEdGraph* G = FBlueprintEditorUtils::CreateNewGraph(Blueprint, FunctionName, UEdGraph::StaticClass(), UEdGraphSchema_K2::StaticClass());
	if (!G) return FString();
	FBlueprintEditorUtils::AddFunctionGraph<UClass>(Blueprint, G, true, nullptr);
	return G->GetName();
}

FString UWordGameToolsLibrary::AddFunctionOverride(UBlueprint* Blueprint, FName FunctionName)
{
	if (!Blueprint || !Blueprint->ParentClass) return FString();
	if (UEdGraph* Existing = FindGraph(Blueprint, FunctionName)) return Existing->GetName();
	UFunction* F = Blueprint->ParentClass->FindFunctionByName(FunctionName);
	if (!F) return FString();
	UClass* Owner = F->GetOwnerClass();
	UEdGraph* G = FBlueprintEditorUtils::CreateNewGraph(Blueprint, FunctionName, UEdGraph::StaticClass(), UEdGraphSchema_K2::StaticClass());
	if (!G) return FString();
	FBlueprintEditorUtils::AddFunctionGraph(Blueprint, G, false, Owner);
	return G->GetName();
}

bool UWordGameToolsLibrary::AddFunctionParam(UBlueprint* Blueprint, FName FunctionName, FName ParamName, const FString& Type, bool bOutput)
{
	UEdGraph* G = FindGraph(Blueprint, FunctionName);
	UK2Node_FunctionEntry* Entry = FindEntry(G);
	FEdGraphPinType PinType;
	if (!Entry || !ParsePinType(Type, PinType)) return false;
	UEdGraphPin* NewPin = nullptr;
	if (bOutput)
	{
		UK2Node_FunctionResult* Result = FBlueprintEditorUtils::FindOrCreateFunctionResultNode(Entry);
		if (!Result) return false;
		Result->Modify();
		NewPin = Result->CreateUserDefinedPin(ParamName, PinType, EGPD_Input, false);
	}
	else
	{
		Entry->Modify();
		NewPin = Entry->CreateUserDefinedPin(ParamName, PinType, EGPD_Output, false);
	}
	FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Blueprint);
	return NewPin != nullptr;
}

bool UWordGameToolsLibrary::RemoveGraph(UBlueprint* Blueprint, FName GraphName)
{
	UEdGraph* G = FindGraph(Blueprint, GraphName);
	if (!G) return false;
	FBlueprintEditorUtils::RemoveGraph(Blueprint, G, EGraphRemoveFlags::Recompile);
	return true;
}

FString UWordGameToolsLibrary::GetFunctionEntryNode(UBlueprint* Blueprint, FName GraphName)
{
	UK2Node_FunctionEntry* Entry = FindEntry(FindGraph(Blueprint, GraphName));
	return Entry ? Entry->GetName() : FString();
}

FString UWordGameToolsLibrary::GetFunctionResultNode(UBlueprint* Blueprint, FName GraphName, bool bCreate)
{
	UEdGraph* G = FindGraph(Blueprint, GraphName);
	if (!G) return FString();
	TArray<UK2Node_FunctionResult*> Results;
	G->GetNodesOfClass(Results);
	if (Results.Num()) return Results[0]->GetName();
	if (!bCreate) return FString();
	UK2Node_FunctionEntry* Entry = FindEntry(G);
	UK2Node_FunctionResult* R = Entry ? FBlueprintEditorUtils::FindOrCreateFunctionResultNode(Entry) : nullptr;
	if (R) FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Blueprint);
	return R ? R->GetName() : FString();
}

// ---------------- Nodes ----------------

FString UWordGameToolsLibrary::AddCallFunctionNode(UBlueprint* Blueprint, FName GraphName, UClass* FunctionClass, FName FunctionName, FVector2D Position)
{
	UEdGraph* G = FindGraph(Blueprint, GraphName);
	if (!G) return FString();
	UClass* C = FunctionClass ? FunctionClass : Blueprint->SkeletonGeneratedClass.Get();
	UFunction* F = C ? C->FindFunctionByName(FunctionName) : nullptr;
	if (!F) return FString();
	G->Modify();
	if (F->HasMetaData(FBlueprintMetadata::MD_ArrayParam))
	{
		FGraphNodeCreator<UK2Node_CallArrayFunction> Creator(*G);
		UK2Node_CallArrayFunction* N = Creator.CreateNode(false);
		N->SetFromFunction(F);
		Creator.Finalize();
		return Place(Blueprint, N, Position);
	}
	FGraphNodeCreator<UK2Node_CallFunction> Creator(*G);
	UK2Node_CallFunction* N = Creator.CreateNode(false);
	N->SetFromFunction(F);
	Creator.Finalize();
	return Place(Blueprint, N, Position);
}

FString UWordGameToolsLibrary::AddMacroNode(UBlueprint* Blueprint, FName GraphName, FName MacroName, FVector2D Position)
{
	UEdGraph* G = FindGraph(Blueprint, GraphName);
	UBlueprint* Macros = LoadObject<UBlueprint>(nullptr, TEXT("/Engine/EditorBlueprintResources/StandardMacros.StandardMacros"));
	if (!G || !Macros) return FString();
	UEdGraph* MacroGraph = nullptr;
	for (UEdGraph* M : Macros->MacroGraphs)
	{
		if (M && M->GetFName() == MacroName) { MacroGraph = M; break; }
	}
	if (!MacroGraph) return FString();
	G->Modify();
	FGraphNodeCreator<UK2Node_MacroInstance> Creator(*G);
	UK2Node_MacroInstance* N = Creator.CreateNode(false);
	N->SetMacroGraph(MacroGraph);
	Creator.Finalize();
	return Place(Blueprint, N, Position);
}

bool UWordGameToolsLibrary::SetupCastNode(UBlueprint* Blueprint, FName GraphName, const FString& NodeName, UClass* TargetClass, bool bPure)
{
	UK2Node_DynamicCast* N = Cast<UK2Node_DynamicCast>(FindNode(FindGraph(Blueprint, GraphName), NodeName));
	if (!N || !TargetClass) return false;
	N->Modify();
	N->TargetType = TargetClass;
	N->ReconstructNode();
	N->SetPurity(bPure);
	FBlueprintEditorUtils::MarkBlueprintAsModified(Blueprint);
	return true;
}

bool UWordGameToolsLibrary::AddNodeInputPin(UBlueprint* Blueprint, FName GraphName, const FString& NodeName)
{
	UEdGraphNode* N = FindNode(FindGraph(Blueprint, GraphName), NodeName);
	IK2Node_AddPinInterface* AddPin = Cast<IK2Node_AddPinInterface>(N);
	if (!AddPin || !AddPin->CanAddPin()) return false;
	N->Modify();
	AddPin->AddInputPin();
	FBlueprintEditorUtils::MarkBlueprintAsModified(Blueprint);
	return true;
}

bool UWordGameToolsLibrary::SetMemberVariableDefault(UBlueprint* Blueprint, FName Name, const FString& DefaultValue)
{
	if (!Blueprint) return false;
	const int32 Index = FBlueprintEditorUtils::FindNewVariableIndex(Blueprint, Name);
	if (Index == INDEX_NONE) return false;
	Blueprint->Modify();
	Blueprint->NewVariables[Index].DefaultValue = DefaultValue;
	FBlueprintEditorUtils::MarkBlueprintAsModified(Blueprint);
	return true;
}

bool UWordGameToolsLibrary::SetVariableInstanceEditable(UBlueprint* Blueprint, FName Name, bool bEditable)
{
	if (!Blueprint || FBlueprintEditorUtils::FindNewVariableIndex(Blueprint, Name) == INDEX_NONE) return false;
	FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(Blueprint, Name, !bEditable);
	return true;
}

bool UWordGameToolsLibrary::SetObjectPropertyFromString(UObject* Object, FName PropertyName, const FString& Value)
{
	if (!Object) return false;
	FProperty* P = FindFProperty<FProperty>(Object->GetClass(), PropertyName);
	if (!P) return false;
	Object->Modify();
	return P->ImportText_Direct(*Value, P->ContainerPtrToValuePtr<void>(Object), Object, PPF_None) != nullptr;
}

FString UWordGameToolsLibrary::AddVariableNode(UBlueprint* Blueprint, FName GraphName, FName VariableName, bool bSetter, FVector2D Position)
{
	UEdGraph* G = FindGraph(Blueprint, GraphName);
	if (!G) return FString();
	G->Modify();
	if (bSetter)
	{
		FGraphNodeCreator<UK2Node_VariableSet> Creator(*G);
		UK2Node_VariableSet* N = Creator.CreateNode(false);
		N->VariableReference.SetSelfMember(VariableName);
		Creator.Finalize();
		return Place(Blueprint, N, Position);
	}
	FGraphNodeCreator<UK2Node_VariableGet> Creator(*G);
	UK2Node_VariableGet* N = Creator.CreateNode(false);
	N->VariableReference.SetSelfMember(VariableName);
	Creator.Finalize();
	return Place(Blueprint, N, Position);
}

FString UWordGameToolsLibrary::AddWidgetEventNode(UWidgetBlueprint* Blueprint, FName GraphName, FName WidgetName, FName DelegateName, FVector2D Position)
{
	UEdGraph* G = FindGraph(Blueprint, GraphName);
	if (!G || !Blueprint->SkeletonGeneratedClass) return FString();
	if (const UK2Node_ComponentBoundEvent* Existing = FKismetEditorUtilities::FindBoundEventForComponent(Blueprint, DelegateName, WidgetName))
	{
		return Existing->GetName();
	}
	FObjectProperty* Prop = FindFProperty<FObjectProperty>(Blueprint->SkeletonGeneratedClass, WidgetName);
	if (!Prop || !Prop->PropertyClass) return FString();
	FMulticastDelegateProperty* Del = FindFProperty<FMulticastDelegateProperty>(Prop->PropertyClass, DelegateName);
	if (!Del) return FString();
	G->Modify();
	FGraphNodeCreator<UK2Node_ComponentBoundEvent> Creator(*G);
	UK2Node_ComponentBoundEvent* N = Creator.CreateNode(false);
	N->InitializeComponentBoundEventParams(Prop, Del);
	Creator.Finalize();
	FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Blueprint);
	return Place(Blueprint, N, Position);
}

FString UWordGameToolsLibrary::AddEventNode(UBlueprint* Blueprint, FName GraphName, FName EventName, FVector2D Position)
{
	UEdGraph* G = FindGraph(Blueprint, GraphName);
	if (!G || !Blueprint->ParentClass) return FString();
	UFunction* F = Blueprint->ParentClass->FindFunctionByName(EventName);
	if (!F) return FString();
	UClass* Owner = F->GetOwnerClass();
	if (UK2Node_Event* Existing = FBlueprintEditorUtils::FindOverrideForFunction(Blueprint, Owner, EventName))
	{
		return Existing->GetName();
	}
	G->Modify();
	FGraphNodeCreator<UK2Node_Event> Creator(*G);
	UK2Node_Event* N = Creator.CreateNode(false);
	N->EventReference.SetExternalMember(EventName, Owner);
	N->bOverrideFunction = true;
	Creator.Finalize();
	FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Blueprint);
	return Place(Blueprint, N, Position);
}

FString UWordGameToolsLibrary::AddNodeOfClass(UBlueprint* Blueprint, FName GraphName, UClass* NodeClass, FVector2D Position)
{
	UEdGraph* G = FindGraph(Blueprint, GraphName);
	if (!G || !NodeClass || !NodeClass->IsChildOf(UEdGraphNode::StaticClass())) return FString();
	G->Modify();
	UEdGraphNode* N = NewObject<UEdGraphNode>(G, NodeClass, NAME_None, RF_Transactional);
	G->AddNode(N, false, false);
	N->CreateNewGuid();
	N->PostPlacedNewNode();
	N->AllocateDefaultPins();
	return Place(Blueprint, N, Position);
}

bool UWordGameToolsLibrary::SetPinDefault(UBlueprint* Blueprint, FName GraphName, const FString& NodeName, FName PinName, const FString& Value)
{
	UEdGraphNode* N = FindNode(FindGraph(Blueprint, GraphName), NodeName);
	UEdGraphPin* P = FindPinOn(N, PinName);
	if (!P) return false;
	const UEdGraphSchema_K2* K2 = GetDefault<UEdGraphSchema_K2>();
	const FName Cat = P->PinType.PinCategory;
	N->Modify();
	if (Cat == UEdGraphSchema_K2::PC_Object || Cat == UEdGraphSchema_K2::PC_Class ||
	    Cat == UEdGraphSchema_K2::PC_SoftObject || Cat == UEdGraphSchema_K2::PC_SoftClass ||
	    Cat == UEdGraphSchema_K2::PC_Interface)
	{
		UObject* O = nullptr;
		if (!Value.IsEmpty())
		{
			const bool bWantsClass = (Cat == UEdGraphSchema_K2::PC_Class || Cat == UEdGraphSchema_K2::PC_SoftClass);
			if (bWantsClass) O = LoadClassOrBlueprintClass(Value);
			else O = StaticLoadObject(UObject::StaticClass(), nullptr, *NormalizeObjectPath(Value));
			if (!O) return false;
		}
		K2->TrySetDefaultObject(*P, O);
	}
	else if (Cat == UEdGraphSchema_K2::PC_Text)
	{
		K2->TrySetDefaultText(*P, FText::FromString(Value));
	}
	else
	{
		K2->TrySetDefaultValue(*P, Value);
	}
	FBlueprintEditorUtils::MarkBlueprintAsModified(Blueprint);
	return true;
}

bool UWordGameToolsLibrary::ConnectPins(UBlueprint* Blueprint, FName GraphName, const FString& NodeA, FName PinA, const FString& NodeB, FName PinB)
{
	UEdGraph* G = FindGraph(Blueprint, GraphName);
	UEdGraphPin* A = FindPinOn(FindNode(G, NodeA), PinA);
	UEdGraphPin* B = FindPinOn(FindNode(G, NodeB), PinB);
	if (!A || !B) return false;
	const bool bOk = GetDefault<UEdGraphSchema_K2>()->TryCreateConnection(A, B);
	if (bOk) FBlueprintEditorUtils::MarkBlueprintAsModified(Blueprint);
	return bOk;
}

bool UWordGameToolsLibrary::BreakPinLinks(UBlueprint* Blueprint, FName GraphName, const FString& NodeName, FName PinName)
{
	UEdGraphPin* P = FindPinOn(FindNode(FindGraph(Blueprint, GraphName), NodeName), PinName);
	if (!P) return false;
	GetDefault<UEdGraphSchema_K2>()->BreakPinLinks(*P, true);
	FBlueprintEditorUtils::MarkBlueprintAsModified(Blueprint);
	return true;
}

bool UWordGameToolsLibrary::RemoveNode(UBlueprint* Blueprint, FName GraphName, const FString& NodeName)
{
	UEdGraphNode* N = FindNode(FindGraph(Blueprint, GraphName), NodeName);
	if (!N) return false;
	FBlueprintEditorUtils::RemoveNode(Blueprint, N, true);
	return true;
}

bool UWordGameToolsLibrary::ReconstructNode(UBlueprint* Blueprint, FName GraphName, const FString& NodeName)
{
	UEdGraphNode* N = FindNode(FindGraph(Blueprint, GraphName), NodeName);
	if (!N) return false;
	N->ReconstructNode();
	FBlueprintEditorUtils::MarkBlueprintAsModified(Blueprint);
	return true;
}

// ---------------- Misc ----------------

FString UWordGameToolsLibrary::CompileBlueprint(UBlueprint* Blueprint)
{
	if (!Blueprint) return TEXT("ERROR: no blueprint");
	FCompilerResultsLog Log;
	Log.SetSourcePath(Blueprint->GetPathName());
	FKismetEditorUtilities::CompileBlueprint(Blueprint, EBlueprintCompileOptions::SkipGarbageCollection, &Log);
	if (Log.NumErrors == 0 && Log.NumWarnings == 0) return TEXT("OK");
	FString R = FString::Printf(TEXT("Errors=%d Warnings=%d\n"), Log.NumErrors, Log.NumWarnings);
	for (const TSharedRef<FTokenizedMessage>& M : Log.Messages)
	{
		R += M->ToText().ToString() + TEXT("\n");
	}
	return R;
}

UBlueprint* UWordGameToolsLibrary::GetLevelBlueprint()
{
	if (!GEditor) return nullptr;
	UWorld* World = GEditor->GetEditorWorldContext().World();
	if (!World || !World->PersistentLevel) return nullptr;
	return World->PersistentLevel->GetLevelScriptBlueprint(false);
}
