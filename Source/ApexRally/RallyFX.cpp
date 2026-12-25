#include "RallyFX.h"
#include "RallyStage.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Camera/PlayerCameraManager.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"

ARallyFX::ARallyFX()
{
	PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.TickGroup = TG_PostUpdateWork; RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	auto Mk = [this](const TCHAR* N, int32 Data) { auto* C = CreateDefaultSubobject<UInstancedStaticMeshComponent>(N); C->SetupAttachment(RootComponent); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetNumCustomDataFloats(Data); C->SetMobility(EComponentMobility::Movable); C->bAffectDistanceFieldLighting = false; return C; };
	Puffs = Mk(TEXT("Puffs"), 3); Puffs->SetCastShadow(false); Stones = Mk(TEXT("Stones"), 0); Stones->SetCastShadow(true);
}
void ARallyFX::BeginPlay()
{
	Super::BeginPlay(); Puffs->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"))); Puffs->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/FX/M_Dust.M_Dust")));
	Stones->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Nature/rock_s.rock_s")));
	const FTransform Z(FQuat::Identity, FVector(0, 0, -1e5), FVector(1e-4)); TA.Init(Z, MaxP); TB.Init(Z, MaxS); Puffs->AddInstances(TA, false, true); Stones->AddInstances(TB, false, true);
	for (TActorIterator<AActor> It(GetWorld()); It; ++It) if (It->ActorHasTag("Knock")) if (auto* C = It->FindComponentByClass<UInstancedStaticMeshComponent>())
	{
		const FString N = C->GetStaticMesh() ? C->GetStaticMesh()->GetName() : FString(); const float Kg = N.Contains(TEXT("fence")) ? 26 : N.Contains(TEXT("chevron")) ? 13 : N.Contains(TEXT("marker")) ? 18 : 3;
		for (int32 i = 0; i < C->GetInstanceCount(); ++i) { FTransform T; C->GetInstanceTransform(i, T, true); const FVector P = T.TransformPosition(N.Contains(TEXT("fence")) ? FVector(150, 0, 0) : FVector::ZeroVector); Cells.Add(FIntPoint(FMath::FloorToInt(P.X / 1000), FMath::FloorToInt(P.Y / 1000)), K.Num()); K.Add({ C, i, T, T, FVector::ZeroVector, FVector::ZeroVector, Kg, 0, 0 }); }
	}
}
void ARallyFX::Dust(const FVector& P, const FVector& V, float Size, float Alpha, float Life, int32 Kind)
{
	if (A.Num() >= MaxP) A.RemoveAtSwap(FMath::RandRange(0, A.Num() / 4)); A.Add({ P, V, 0, Life, Size, Size * FMath::FRandRange(3.2f, 5.f), Alpha, FMath::FRand() * 6.28f, FMath::FRandRange(-.5f, .5f), FMath::FRand(), Kind });
}
void ARallyFX::Stone(const FVector& P, const FVector& V, float Size)
{
	if (B.Num() >= MaxS) B.RemoveAt(0, 40, EAllowShrinking::No); B.Add({ P, V, 0, FMath::FRandRange(1.2f, 3.f), Size, FQuat(FRotator(FMath::FRand() * 360, FMath::FRand() * 360, 0)), FMath::VRand() * FMath::FRandRange(4.f, 22.f), false });
}
float ARallyFX::Knock(const FTransform& Car, const FVector& Vel, FVector& At)
{
	float Sum = 0; const FVector C = Car.GetLocation(); if (Vel.SizeSquared() < 160 * 160) return 0; const FIntPoint Q(FMath::FloorToInt(C.X / 1000), FMath::FloorToInt(C.Y / 1000));
	for (int32 x = -1; x <= 1; ++x) for (int32 y = -1; y <= 1; ++y) for (auto It = Cells.CreateConstKeyIterator(Q + FIntPoint(x, y)); It; ++It)
	{
		FKnock& N = K[It.Value()]; if (N.State) continue; const bool Fence = N.Kg > 20; bool Hit = false; for (int32 k = 0; k < (Fence ? 4 : 1) && !Hit; ++k) { const FVector L = Car.InverseTransformPosition(N.T.TransformPosition(FVector(k * 95, 0, 0))); Hit = FMath::Abs(L.X) < 212 && FMath::Abs(L.Y) < 97 && L.Z > -140 && L.Z < 90; if (Hit) At = Car.TransformPosition(FVector(L.X, L.Y, 55)); } if (!Hit) continue;
		N.State = 1; N.Age = 0; N.V = Vel * FMath::FRandRange(.55f, .95f) + FVector(0, 0, FMath::FRandRange(180.f, 460.f)) + FMath::VRand() * 130; N.W = FVector::CrossProduct(FVector::UpVector, Vel.GetSafeNormal()) * FMath::FRandRange(3.f, 9.f) + FMath::VRand() * 3; Flying.Add(It.Value()); Sum += N.Kg;
	}
	return Sum;
}
void ARallyFX::Restore() { for (FKnock& N : K) if (N.State) { N.State = 0; N.T = N.T0; N.C->UpdateInstanceTransform(N.Idx, N.T0, true, true, true); } Flying.Reset(); }
void ARallyFX::Clear() { A.Reset(); B.Reset(); }
void ARallyFX::Tick(float Dt)
{
	Super::Tick(Dt); Dt = FMath::Min(Dt, .05f); const FRallyStage& St = FRallyStage::Get(); auto* PC = UGameplayStatics::GetPlayerCameraManager(this, 0); if (!PC || !St.bValid || !TA.Num()) return;
	const FVector Cam = PC->GetCameraLocation(); const FTransform Hide(FQuat::Identity, FVector(0, 0, -1e5), FVector(1e-4)); const FVector Wind(70, 45, 12);
	for (int32 i = A.Num() - 1; i >= 0; --i) { FPuff& P = A[i]; P.Age += Dt; if (P.Age > P.Life) { A.RemoveAtSwap(i); continue; } P.V += ((P.Kind == 1 ? Wind + FVector(0, 0, 130) : Wind) - P.V) * FMath::Min(1.f, Dt * 1.9f); P.P += P.V * Dt; P.Rot += P.Spin * Dt; }
	A.Sort([&](const FPuff& L, const FPuff& R) { return FVector::DistSquared(L.P, Cam) > FVector::DistSquared(R.P, Cam); });              // back to front
	for (int32 i = 0; i < MaxP; ++i)
	{
		if (i >= A.Num()) { TA[i] = Hide; continue; } const FPuff& P = A[i]; const float T = P.Age / P.Life, Sz = FMath::Lerp(P.Size0, P.Size1, FMath::Sqrt(T)); const FVector D = (Cam - P.P); const float Dist = D.Size();
		const FVector N = D / FMath::Max(Dist, 1.f); FVector R = FVector::CrossProduct(FVector::UpVector, N).GetSafeNormal(); const FVector U = N ^ R; const FVector X = R * FMath::Cos(P.Rot) + U * FMath::Sin(P.Rot); TA[i] = FTransform(FRotationMatrix::MakeFromXZ(X, N).ToQuat(), P.P, FVector(Sz / 100, Sz / 100, 1));
		const float Fade = FMath::Clamp((Dist - Sz * .35f) / (Sz * .8f), 0.f, 1.f), Al = P.Alpha * FMath::Min(1.f, P.Age / .05f) * FMath::Square(1 - T) * Fade; Puffs->SetCustomDataValue(i, 0, Al, false); Puffs->SetCustomDataValue(i, 1, P.Seed, false); Puffs->SetCustomDataValue(i, 2, P.Kind, false);
	}
	Puffs->BatchUpdateInstancesTransforms(0, TA, true, true, true);
	for (int32 i = Flying.Num() - 1; i >= 0; --i)
	{
		FKnock& N = K[Flying[i]]; N.Age += Dt; N.V.Z -= 981 * Dt; FVector P = N.T.GetLocation() + N.V * Dt; const float W = N.W.Size(); N.T.SetRotation((FQuat(N.W / FMath::Max(W, .01f), W * Dt) * N.T.GetRotation()).GetNormalized()); const float G = St.Height(P.X * .01, P.Y * .01) * 100 + 8;
		if (P.Z < G) { P.Z = G; N.V = FVector(N.V.X * .6f, N.V.Y * .6f, FMath::Abs(N.V.Z) * .28f); N.W *= .55f; } N.T.SetLocation(P); N.C->UpdateInstanceTransform(N.Idx, N.T, true, true, true); if (N.Age > 1.2f && N.V.SizeSquared() < 3600) { N.State = 2; Flying.RemoveAtSwap(i); }
	}
	for (int32 i = B.Num() - 1; i >= 0; --i)
	{
		FStone& S = B[i]; S.Age += Dt; if (S.Age > S.Life) { B.RemoveAt(i, 1, EAllowShrinking::No); continue; } if (S.bRest) continue; S.V.Z -= 981 * Dt; S.P += S.V * Dt; const float W = S.Ax.Size(); S.Q = FQuat(S.Ax / FMath::Max(W, .01f), W * Dt) * S.Q;
		const float G = St.Height(S.P.X * .01, S.P.Y * .01) * 100; if (S.P.Z < G) { S.P.Z = G; if (S.V.Z > -90) S.bRest = true; S.V.Z *= -.32f; S.V.X *= .55f; S.V.Y *= .55f; S.Ax *= .6f; }
	}
	for (int32 i = 0; i < MaxS; ++i) TB[i] = i < B.Num() ? FTransform(B[i].Q, B[i].P, FVector(B[i].Size / 100)) : Hide;
	Stones->BatchUpdateInstancesTransforms(0, TB, true, true, true);
}
