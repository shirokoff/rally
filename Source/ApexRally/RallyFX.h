#pragma once
#include "Components/InstancedStaticMeshComponent.h"
#include "GameFramework/Actor.h"
#include "RallyFX.generated.h"

struct FPuff { FVector P, V; float Age, Life, Size0, Size1, Alpha, Rot, Spin, Seed; int32 Kind; };
struct FKnock { TObjectPtr<UInstancedStaticMeshComponent> C; int32 Idx; FTransform T0, T; FVector V, W; float Kg, Age; uint8 State; };   // 0 standing, 1 flying, 2 lying
struct FStone { FVector P, V; float Age, Life, Size; FQuat Q; FVector Ax; bool bRest; };
/** Dust, smoke and flying gravel, drawn as instances and simulated on the CPU. */
UCLASS() class APEXRALLY_API ARallyFX : public AActor
{
	GENERATED_BODY()
public:
	ARallyFX(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	void Dust(const FVector& P, const FVector& V, float Size, float Alpha, float Life, int32 Kind = 0);     // 0 dust, 1 smoke/steam, 2 sparks-grey debris dust
	void Stone(const FVector& P, const FVector& V, float Size);
	/** Breakable roadside furniture: returns the mass (kg) the car just hit, and where. */
	float Knock(const FTransform& Car, const FVector& Vel, FVector& At);
	void Restore(); void Clear();
private:
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Puffs; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Stones;
	TArray<FKnock> K; TMultiMap<FIntPoint, int32> Cells; TArray<int32> Flying;
	TArray<FPuff> A; TArray<FStone> B; TArray<FTransform> TA, TB; static constexpr int32 MaxP = 520, MaxS = 700;
};
