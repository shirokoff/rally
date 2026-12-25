#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
#include "RallyBuild.generated.h"
class UStaticMesh; class UMaterial; class UMaterialInterface; class UMaterialExpression; class ULandscapeGrassType; class ULandscapeLayerInfoObject; class AActor;
/** Editor-only helpers called from Tools/ue_build.py. */
UCLASS() class URallyBuild : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()
public:
	/** One convex hull per loose piece of the mesh. */
	UFUNCTION(BlueprintCallable, Category = "Rally") static void MakeConvexCollision(UStaticMesh* Mesh);
	UFUNCTION(BlueprintCallable, Category = "Rally") static void MakeCapsuleCollision(UStaticMesh* Mesh, float Radius, float Height);
	UFUNCTION(BlueprintCallable, Category = "Rally") static void MakeHullCollision(UStaticMesh* Mesh);
	UFUNCTION(BlueprintCallable, Category = "Rally") static void SetupMesh(UStaticMesh* Mesh, bool bNanite, bool bFoliage, bool bCpu, float KeepTris);
	UFUNCTION(BlueprintCallable, Category = "Rally") static AActor* BuildLandscape(UMaterialInterface* Mat, const TArray<FName>& Layers, const FString& DataDir, const FString& AssetPath);
	/** Drops terrain triangles whose loss moves the surface by less than ErrorCm; the full grid takes 480 MB in the package. */
	UFUNCTION(BlueprintCallable, Category = "Rally") static void TrimTerrain(float ErrorCm);
	/** Clear coat amount / roughness pins, which Python cannot reach. */
	UFUNCTION(BlueprintCallable, Category = "Rally") static void ConnectCoat(UMaterial* Mat, UMaterialExpression* Amount, UMaterialExpression* Rough);
	UFUNCTION(BlueprintCallable, Category = "Rally") static void AddGrass(UMaterial* Mat, const TArray<FName>& Layers, const TArray<ULandscapeGrassType*>& Types);
	UFUNCTION(BlueprintCallable, Category = "Rally") static void SetGrass(ULandscapeGrassType* Type, const TArray<UStaticMesh*>& Meshes, const TArray<float>& Density, float ScaleMin, float ScaleMax, float Cull, bool bShadow);
	UFUNCTION(BlueprintCallable, Category = "Rally") static int32 Scatter(const FString& Label, UStaticMesh* Mesh, const FString& File, bool bCollide, float CullMetres, float Scale, bool bShadow, FName Tag, float MinMetres);
	/** cards that take over from the tree meshes beyond NearMetres; Shade is never seen, it only throws the shadow */
	UFUNCTION(BlueprintCallable, Category = "Rally") static int32 ScatterFar(const FString& Label, UStaticMesh* Card, UStaticMesh* Shade, const FString& File, float NearMetres, float ShadeNearMetres);
};
