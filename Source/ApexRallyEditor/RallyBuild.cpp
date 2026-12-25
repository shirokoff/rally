#include "RallyBuild.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Editor.h"
#include "Engine/StaticMesh.h"
#include "Landscape.h"
#include "Rendering/NaniteResources.h"
#include "EngineUtils.h"
#include "LandscapeGrassType.h"
#include "LandscapeInfo.h"
#include "LandscapeSubsystem.h"
#include "LandscapeNaniteComponent.h"
#include "LandscapeLayerInfoObject.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpressionLandscapeGrassOutput.h"
#include "Materials/MaterialExpressionLandscapeLayerSample.h"
#include "Misc/FileHelper.h"
#include "PhysicsEngine/BodySetup.h"
#include "StaticMeshResources.h"
#include "UObject/Package.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"

static UBodySetup* Fresh(UStaticMesh* M) { M->CreateBodySetup(); UBodySetup* B = M->GetBodySetup(); B->Modify(); B->RemoveSimpleCollision(); B->CollisionTraceFlag = CTF_UseSimpleAsComplex; return B; }
static void Done(UStaticMesh* M, UBodySetup* B) { B->InvalidatePhysicsData(); B->CreatePhysicsMeshes(); M->bCustomizedCollision = true; M->MarkPackageDirty(); }
void URallyBuild::MakeConvexCollision(UStaticMesh* M)
{
	UBodySetup* B = Fresh(M); const FStaticMeshLODResources& L = M->GetRenderData()->LODResources[0]; const auto& P = L.VertexBuffers.PositionVertexBuffer; TArray<FVector> V; TArray<int32> Id, Par; TMap<FIntVector, int32> Map;
	for (uint32 i = 0; i < P.GetNumVertices(); ++i) { const FVector Q(P.VertexPosition(i)); const FIntVector K(FMath::RoundToInt(Q.X * 20), FMath::RoundToInt(Q.Y * 20), FMath::RoundToInt(Q.Z * 20)); if (int32* F = Map.Find(K)) Id.Add(*F); else { Id.Add(V.Num()); Map.Add(K, V.Num()); Par.Add(V.Num()); V.Add(Q); } }
	TFunction<int32(int32)> Root = [&](int32 a) { while (Par[a] != a) a = Par[a]; return a; }; const FIndexArrayView I = L.IndexBuffer.GetArrayView(); for (int32 t = 0; t + 2 < I.Num(); t += 3) { const int32 a = Root(Id[I[t]]); Par[Root(Id[I[t + 1]])] = a; Par[Root(Id[I[t + 2]])] = Root(a); }
	TMap<int32, TArray<FVector>> Pieces; for (int32 i = 0; i < V.Num(); ++i) Pieces.FindOrAdd(Root(i)).Add(V[i]); for (auto& K : Pieces) if (K.Value.Num() >= 4) { FKConvexElem E; E.VertexData = K.Value; E.UpdateElemBox(); B->AggGeom.ConvexElems.Add(E); }
	UE_LOG(LogTemp, Display, TEXT("BUILD convex pieces %d"), B->AggGeom.ConvexElems.Num()); Done(M, B);
}
void URallyBuild::MakeHullCollision(UStaticMesh* M)
{
	UBodySetup* B = Fresh(M); const auto& P = M->GetRenderData()->LODResources[0].VertexBuffers.PositionVertexBuffer; FKConvexElem E; TMap<FIntVector, bool> Seen;           // extreme points over a sphere of directions
	for (int32 k = 0; k < 42; ++k) { const float Z = 1 - 2 * (k + .5f) / 42, R = FMath::Sqrt(1 - Z * Z), A = k * 2.39996f; const FVector3f D(R * FMath::Cos(A), R * FMath::Sin(A), Z); float Best = -1e9; FVector3f Q; for (uint32 i = 0; i < P.GetNumVertices(); i += 3) { const float S = P.VertexPosition(i) | D; if (S > Best) { Best = S; Q = P.VertexPosition(i); } } const FIntVector K(Q); if (!Seen.Contains(K)) { Seen.Add(K, true); E.VertexData.Add(FVector(Q)); } }
	E.UpdateElemBox(); B->AggGeom.ConvexElems.Add(E); Done(M, B);
}
void URallyBuild::MakeCapsuleCollision(UStaticMesh* M, float R, float H) { UBodySetup* B = Fresh(M); FKSphylElem S(R, H); S.Center = FVector(0, 0, H * .5f); B->AggGeom.SphylElems.Add(S); Done(M, B); }
void URallyBuild::SetupMesh(UStaticMesh* M, bool bNanite, bool bFoliage, bool bCpu, float Keep)
{
	M->Modify(); FMeshNaniteSettings N = M->GetNaniteSettings(); N.bEnabled = bNanite; N.KeepPercentTriangles = Keep; N.FallbackTarget = ENaniteFallbackTarget::PercentTriangles; N.FallbackPercentTriangles = bFoliage ? .02f : .06f; if (bFoliage) N.ShapePreservation = ENaniteShapePreservation::PreserveArea; M->SetNaniteSettings(N); M->bAllowCPUAccess = bCpu;
	for (int32 i = 0; i < M->GetNumSourceModels(); ++i) { auto& S = M->GetSourceModel(i).BuildSettings; S.bGenerateLightmapUVs = false; S.bRecomputeNormals = false; S.bRecomputeTangents = true; S.bUseFullPrecisionUVs = true; S.DistanceFieldResolutionScale = bFoliage ? 0.f : 1.f; } M->bGenerateMeshDistanceField = !bFoliage; M->Build(true); M->PostEditChange(); M->MarkPackageDirty();
}
AActor* URallyBuild::BuildLandscape(UMaterialInterface* Mat, const TArray<FName>& Layers, const FString& Dir, const FString& AssetPath)
{
	UWorld* W = GEditor->GetEditorWorldContext().World(); FString T; TSharedPtr<FJsonObject> J; FFileHelper::LoadFileToString(T, *(Dir / TEXT("../Content/StageData/stage.json"))); FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(T), J); const int32 N = J->GetIntegerField(TEXT("n")); const double Cell = J->GetNumberField(TEXT("cell")) * 100, Half = J->GetNumberField(TEXT("half")) * 100, Z0 = J->GetNumberField(TEXT("zmin")) * 100, R = J->GetNumberField(TEXT("zmax")) * 100 - Z0;
	TArray<uint8> Raw; FFileHelper::LoadFileToArray(Raw, *(Dir / TEXT("height.r16"))); TArray<uint16> H; H.SetNumUninitialized(N * N); check(Raw.Num() == N * N * 2); FMemory::Memcpy(H.GetData(), Raw.GetData(), Raw.Num());
	TArray<FLandscapeImportLayerInfo> Li; TArray<ULandscapeLayerInfoObject*> Objs;
	for (FName L : Layers)
	{
		const FString An = FString::Printf(TEXT("LI_%s"), *L.ToString()), Pn = AssetPath / An; UPackage* Pk = CreatePackage(*Pn); auto* O = LoadObject<ULandscapeLayerInfoObject>(nullptr, *(Pn + TEXT(".") + An), nullptr, LOAD_NoWarn | LOAD_Quiet); if (!O) { O = NewObject<ULandscapeLayerInfoObject>(Pk, *An, RF_Public | RF_Standalone); FAssetRegistryModule::AssetCreated(O); } O->SetLayerName(L, false); O->SetBlendMethod(ELandscapeTargetLayerBlendMethod::FinalWeightBlending, false); Pk->MarkPackageDirty(); Objs.Add(O);
		FLandscapeImportLayerInfo I(L); I.LayerInfo = O; FFileHelper::LoadFileToArray(I.LayerData, *(Dir / FString::Printf(TEXT("w_%s.r8"), *L.ToString()))); Li.Add(MoveTemp(I));
	}
	const double ScaleZ = R * 128 / 65535; ALandscape* L = W->SpawnActor<ALandscape>(FVector(-Half, -Half, Z0 + 32768. / 65535 * R), FRotator::ZeroRotator); L->LandscapeMaterial = Mat; L->SetActorRelativeScale3D(FVector(Cell, Cell, ScaleZ));
	TMap<FGuid, TArray<uint16>> Hm; Hm.Add(FGuid(), MoveTemp(H)); TMap<FGuid, TArray<FLandscapeImportLayerInfo>> Lm; Lm.Add(FGuid(), MoveTemp(Li)); L->StaticLightingLOD = 2; L->Import(FGuid::NewGuid(), 0, 0, N - 1, N - 1, 2, 63, Hm, nullptr, Lm, ELandscapeImportAlphamapType::Additive, TArrayView<const FLandscapeLayer>());
	ULandscapeInfo* Inf = L->GetLandscapeInfo(); Inf->UpdateLayerInfoMap(L); for (int32 i = 0; i < Layers.Num(); ++i) { L->AddTargetLayer(Layers[i], FLandscapeTargetLayerSettings(Objs[i])); const int32 K = Inf->GetLayerInfoIndex(Layers[i]); if (K != INDEX_NONE) Inf->Layers[K].LayerInfoObj = Objs[i]; }
	L->SetActorLabel(TEXT("RidgeLandscape"));
	// Nanite terrain: the plain one covers so much of the shadow maps that the engine warns about it at start-up
	if (FBoolProperty* Pr = FindFProperty<FBoolProperty>(ALandscapeProxy::StaticClass(), TEXT("bEnableNanite"))) Pr->SetPropertyValue_InContainer(L, true);
	if (auto* Sub = W->GetSubsystem<ULandscapeSubsystem>()) { ALandscapeProxy* Px[] = { L }; Sub->BuildNanite(UE::Landscape::EBuildFlags::ForceRebuild, Px); } UE_LOG(LogTemp, Display, TEXT("LogPython: BUILD terrain nanite %d components %d"), L->IsNaniteEnabled(), L->NaniteComponents.Num()); TrimTerrain(1.5f); return L;
}
void URallyBuild::TrimTerrain(float ErrorCm)
{
	UWorld* W = GEditor->GetEditorWorldContext().World(); int64 Tris = 0, Bytes = 0; int32 Num = 0;
	for (TActorIterator<ALandscapeProxy> It(W); It; ++It) for (ULandscapeNaniteComponent* C : It->NaniteComponents)
	{
		UStaticMesh* M = C ? C->GetStaticMesh() : nullptr; if (!M) continue;
		if (!M->IsMeshDescriptionValid(0)) { UE_LOG(LogTemp, Error, TEXT("BUILD trim: no source mesh in %s"), *M->GetName()); continue; }
		const FVector S = M->GetBoundingBox().GetSize(); const double A = 2 * (S.X * S.Y + S.Y * S.Z + S.X * S.Z);      // the engine takes the error relative to the size of the mesh
		FMeshNaniteSettings N = M->GetNaniteSettings(); N.TrimRelativeError = ErrorCm / (.01 * FMath::Sqrt(FMath::Min(2 * S.X * S.Y, A))); M->SetNaniteSettings(N); M->Build(true); ++Num;
		if (const FStaticMeshRenderData* R = M->GetRenderData()) if (R->NaniteResourcesPtr.IsValid()) { Tris += R->NaniteResourcesPtr->NumInputTriangles; Bytes += R->NaniteResourcesPtr->StreamablePages.GetBulkDataSize(); }
		C->MarkRenderStateDirty(); It->MarkPackageDirty();
	}
	UE_LOG(LogTemp, Display, TEXT("LogPython: BUILD terrain trimmed to %.1f cm: %d pieces, %lld triangles in, %.1f MB of detail"), ErrorCm, Num, Tris, Bytes / 1e6);
}
void URallyBuild::SetGrass(ULandscapeGrassType* G, const TArray<UStaticMesh*>& Me, const TArray<float>& De, float S0, float S1, float Cull, bool bShadow)
{
	G->Modify(); G->GrassVarieties.Reset(); for (int32 i = 0; i < Me.Num(); ++i) { FGrassVariety V; V.GrassMesh = Me[i]; V.GrassDensity = FPerPlatformFloat(De[i]); V.bUseGrid = true; V.PlacementJitter = 1; V.StartCullDistance = FPerPlatformInt(Cull * 70); V.EndCullDistance = FPerPlatformInt(Cull * 100); V.GrassDensityQuality = FPerQualityLevelFloat(De[i]); V.StartCullDistanceQuality = FPerQualityLevelInt(Cull * 70); V.EndCullDistanceQuality = FPerQualityLevelInt(Cull * 100); V.Scaling = EGrassScaling::Uniform; V.ScaleX = FFloatInterval(S0, S1); V.RandomRotation = true; V.AlignToSurface = true; V.bCastDynamicShadow = bShadow; V.bCastContactShadow = false; V.bReceivesDecals = false; V.InstanceWorldPositionOffsetDisableDistance = 1200; G->GrassVarieties.Add(V); } G->MarkPackageDirty();
}
void URallyBuild::AddGrass(UMaterial* M, const TArray<FName>& Ls, const TArray<ULandscapeGrassType*>& Ts)
{
	auto* G = NewObject<UMaterialExpressionLandscapeGrassOutput>(M); M->GetExpressionCollection().AddExpression(G); G->Material = M; G->GrassTypes.Reset();
	for (int32 i = 0; i < Ls.Num(); ++i) { auto* S = NewObject<UMaterialExpressionLandscapeLayerSample>(M); S->ParameterName = Ls[i]; S->Material = M; M->GetExpressionCollection().AddExpression(S); FGrassInput I(FName(*FString::Printf(TEXT("G%d"), i))); I.GrassType = Ts[i]; I.Input.Expression = S; G->GrassTypes.Add(I); }
	M->PostEditChange(); M->MarkPackageDirty();
}
int32 URallyBuild::Scatter(const FString& Label, UStaticMesh* Mesh, const FString& File, bool bCollide, float Cull, float Scale, bool bShadow, FName Tag, float MinMetres)
{
	TArray<uint8> Raw; if (!Mesh || !FFileHelper::LoadFileToArray(Raw, *File)) { UE_LOG(LogTemp, Error, TEXT("BUILD scatter %s failed"), *Label); return 0; } const float* D = reinterpret_cast<const float*>(Raw.GetData()); const int32 N = Raw.Num() / 28; TArray<FTransform> T; T.Reserve(N);
	for (int32 i = 0; i < N; ++i, D += 7) T.Add(FTransform(FRotator(D[4], D[3], D[5]), FVector(D[0], D[1], D[2]) * 100, FVector(D[6] * Scale)));
	UWorld* W = GEditor->GetEditorWorldContext().World(); AActor* A = W->SpawnActor<AActor>(); A->SetActorLabel(Label); auto* C = NewObject<UInstancedStaticMeshComponent>(A, TEXT("Instances"), RF_Transactional); A->SetRootComponent(C); A->AddInstanceComponent(C); C->SetMobility(Tag.IsNone() ? EComponentMobility::Static : EComponentMobility::Movable); C->SetStaticMesh(Mesh); C->SetCollisionEnabled(bCollide ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision); if (bCollide) C->SetCollisionProfileName(TEXT("BlockAll"));
	C->SetCastShadow(bShadow); if (Cull > 0) C->SetCullDistances(int32(Cull * 85), int32(Cull * 100)); C->InstanceMinDrawDistance = int32(MinMetres * 100); C->bAffectDistanceFieldLighting = false; C->WorldPositionOffsetDisableDistance = 1800; C->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid; C->RegisterComponent(); C->AddInstances(T, false, true); if (!Tag.IsNone()) A->Tags.Add(Tag); return N;
}
int32 URallyBuild::ScatterFar(const FString& Label, UStaticMesh* Card, UStaticMesh* Shade, const FString& File, float NearMetres, float ShadeNearMetres)
{
	TArray<uint8> Raw; if (!Card || !FFileHelper::LoadFileToArray(Raw, *File)) { UE_LOG(LogTemp, Error, TEXT("BUILD far scatter %s failed"), *Label); return 0; } const float* D = reinterpret_cast<const float*>(Raw.GetData()); const int32 N = Raw.Num() / 28; TArray<FTransform> T; T.Reserve(N);
	for (int32 i = 0; i < N; ++i, D += 7) T.Add(FTransform(FRotator(D[4], D[3], D[5]), FVector(D[0], D[1], D[2]) * 100, FVector(D[6])));
	for (int32 k = 0; k < 2; ++k)
	{
		UStaticMesh* M = k ? Shade : Card; if (!M) continue; AActor* A = GEditor->GetEditorWorldContext().World()->SpawnActor<AActor>(); A->SetActorLabel(Label + (k ? TEXT("_shade") : TEXT("_card"))); auto* C = NewObject<UInstancedStaticMeshComponent>(A, TEXT("Instances"), RF_Transactional); A->SetRootComponent(C); A->AddInstanceComponent(C); C->SetMobility(EComponentMobility::Static);
		C->SetStaticMesh(M); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->bAffectDistanceFieldLighting = false; C->bAffectDynamicIndirectLighting = false; C->InstanceMinDrawDistance = int32((k ? ShadeNearMetres : NearMetres) * 100); C->SetCullDistances(2000000, 2000000); /* the minimum is ignored without a maximum */ C->SetCastShadow(k == 1);
		if (k) { C->SetHiddenInGame(true); C->bCastHiddenShadow = true; C->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Static; } else C->WorldPositionOffsetDisableDistance = 0;
		C->RegisterComponent(); C->AddInstances(T, false, true);
	}
	return N;
}
void URallyBuild::ConnectCoat(UMaterial* M, UMaterialExpression* A, UMaterialExpression* R)
{
	M->GetExpressionInputForProperty(MP_CustomData0)->Connect(0, A); M->GetExpressionInputForProperty(MP_CustomData1)->Connect(0, R); M->MarkPackageDirty();
}
