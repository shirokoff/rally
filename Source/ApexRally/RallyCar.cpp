#include "RallyCar.h"
#include "RallyStage.h"
#include "RallyAudio.h"
#include "RallyFX.h"
#include "ProceduralMeshComponent.h"
#include "KismetProceduralMeshLibrary.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "RallyHud.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/SpotLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "PhysicsProxy/SingleParticlePhysicsProxy.h"
#include "PBDRigidsSolver.h"
#include "Physics/Experimental/PhysScene_Chaos.h"
#include "PhysicsEngine/BodySetup.h"

static UStaticMesh* CarMesh(const TCHAR* N) { return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Car/%s.%s"), N, N)); }
static float HashN(const FVector& P, float S) { return FMath::PerlinNoise3D(P / S); }

ARallyCar::ARallyCar()
{
	PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.TickGroup = TG_PostPhysics; bAsyncPhysicsTickEnabled = true;
	Hull = CreateDefaultSubobject<UStaticMeshComponent>("Hull"); RootComponent = Hull; Body = CreateDefaultSubobject<USceneComponent>("Body"); Body->SetupAttachment(Hull);
	Camera = CreateDefaultSubobject<UCameraComponent>("Camera"); Camera->SetupAttachment(Hull); Camera->SetUsingAbsoluteLocation(true); Camera->SetUsingAbsoluteRotation(true);
	Audio = CreateDefaultSubobject<URallyAudio>("Audio"); Audio->SetupAttachment(Hull);
}
void ARallyCar::BuildPanel(const TCHAR* Name, float Tough)
{
	UStaticMesh* M = CarMesh(Name); if (!M) { UE_LOG(LogTemp, Error, TEXT("Rally: missing car mesh %s"), Name); return; }
	FCarPanel P; P.Name = Name; P.Toughness = Tough; auto* PM = NewObject<UProceduralMeshComponent>(this); PM->SetupAttachment(Body); PM->RegisterComponent(); PM->SetCollisionEnabled(ECollisionEnabled::NoCollision); PM->bUseAsyncCooking = false; P.Mesh = PM; Procs.Add(PM);
	const int32 Num = M->GetNumSections(0); P.Center = M->GetBounds().Origin;
	for (int32 s = 0; s < Num; ++s)
	{
		FCarPanel::FSec S; TArray<FProcMeshTangent> T; UKismetProceduralMeshLibrary::GetSectionFromStaticMesh(M, 0, s, S.V, S.I, S.N, S.UV, T); S.T = T; S.V0 = S.V; S.C.Init(FColor(0, 0, 0, 255), S.V.Num()); S.Weld.SetNum(S.V.Num());
		TMap<FIntVector, int32> Map; for (int32 i = 0; i < S.V.Num(); ++i) { const FIntVector K(FMath::RoundToInt(S.V[i].X * 40), FMath::RoundToInt(S.V[i].Y * 40), FMath::RoundToInt(S.V[i].Z * 40)); if (int32* F = Map.Find(K)) S.Weld[i] = *F; else { S.Weld[i] = Map.Num(); Map.Add(K, S.Weld[i]); } } S.Welds = Map.Num();
		PM->CreateMeshSection(s, S.V, S.I, S.N, S.UV, S.C, S.T, false); UMaterialInterface* Mat = M->GetMaterial(s);
		if (Mat && Mat->GetName().Contains(TEXT("CarPaint"))) { auto* D = UMaterialInstanceDynamic::Create(Mat, this); Paint.Add(D); Mat = D; } PM->SetMaterial(s, Mat); P.S.Add(MoveTemp(S));
	}
	Fresh.Add(P.S); Panels.Add(MoveTemp(P));
}
void ARallyCar::PrepBody()
{	// the engine may create the body a frame or two late, so this is retried from Tick
	FBodyInstance* BI = Hull->GetBodyInstance(); if (bBody || !BI || !BI->IsValidBodyInstance()) return; const FRallyTune& T = Sim.T;
	Hull->SetMassOverrideInKg(NAME_None, T.Mass); Hull->SetLinearDamping(0); Hull->SetAngularDamping(.02f);
	const FVector Com = Hull->GetComponentTransform().InverseTransformPosition(Hull->GetCenterOfMass()); Hull->SetCenterOfMass(FVector(0, 0, T.CGz * 100) - Com);
	const FVector I = Hull->GetInertiaTensor(); if (I.GetMin() <= 0) return; BI->SleepFamily = ESleepFamily::Custom; BI->CustomSleepThresholdMultiplier = 0; BI->UpdateMassProperties();
	UE_LOG(LogTemp, Display, TEXT("RALLY body mass %.1f inertia %s com %s"), Hull->GetMass(), *(Hull->GetInertiaTensor() * 1e-4).ToCompactString(), *Hull->GetComponentTransform().InverseTransformPosition(Hull->GetCenterOfMass()).ToCompactString()); bBody = true;
}
void ARallyCar::BeginPlay()
{
	Super::BeginPlay();
	Hull->SetStaticMesh(CarMesh(TEXT("collision"))); Hull->SetVisibility(false); Hull->SetCollisionProfileName(TEXT("Vehicle")); Hull->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics); Hull->SetNotifyRigidBodyCollision(true); Hull->SetUseCCD(true); Hull->OnComponentHit.AddDynamic(this, &ARallyCar::OnHit);
	Hull->SetSimulatePhysics(true); if (!Hull->GetBodyInstance()->IsValidBodyInstance()) Hull->RecreatePhysicsState(); PrepBody();
	{ auto* PM = NewObject<UPhysicalMaterial>(this); PM->Friction = .32f; PM->Restitution = .08f; PM->bOverrideFrictionCombineMode = true; PM->FrictionCombineMode = EFrictionCombineMode::Min; Hull->SetPhysMaterialOverride(PM); }
	struct { const TCHAR* N; float T; } Ps[] = { {TEXT("body"),0},{TEXT("bonnet"),15},{TEXT("bumper_f"),10},{TEXT("bumper_r"),10},{TEXT("door_l"),17},{TEXT("door_r"),17},{TEXT("fender_l"),0},{TEXT("fender_r"),0},{TEXT("wing"),12},{TEXT("mirror_l"),3.5f},{TEXT("mirror_r"),3.5f} };
	for (auto& P : Ps) BuildPanel(P.N, P.T);
	for (auto& P : Panels) if (P.Name == "bonnet") P.Hinge = FVector(100, 0, 92); else if (P.Name == "wing") P.Hinge = FVector(-150, 0, 120); else P.Hinge = P.Center;
	auto SM = [&](const TCHAR* N, USceneComponent* Par, bool bInside = false) { auto* C = NewObject<UStaticMeshComponent>(this); C->SetStaticMesh(CarMesh(N)); C->SetupAttachment(Par); C->RegisterComponent(); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); if (bInside) { Inside.Add(C); C->SetVisibility(false); } return C; };
	Chassis = SM(TEXT("chassis"), Body); Lamps = SM(TEXT("lamps"), Body);
	for (int32 i = 0; i < Lamps->GetNumMaterials(); ++i) if (Lamps->GetMaterial(i) && Lamps->GetMaterial(i)->GetName().Contains(TEXT("TailLamp"))) TailMat = Lamps->CreateDynamicMaterialInstance(i);
	for (int32 i = 0; i < 4; ++i) { Wheels.Add(SM(TEXT("wheel"), Hull)); Brakes.Add(SM(TEXT("brake"), Hull)); }
	auto* CK = SM(TEXT("cockpit"), Body, true); auto* MG = SM(TEXT("mirror_glass"), Body, true); Steering = SM(TEXT("steering"), Body, true); Steering->SetRelativeLocationAndRotation(FVector(22, -36, 83.5f), FRotator(-20, 0, 0)); SM(TEXT("hand_l"), Steering, true); SM(TEXT("hand_r"), Steering, true);
	DashRT = NewObject<UTextureRenderTarget2D>(this); DashRT->InitCustomFormat(768, 768, PF_B8G8R8A8, false); DashRT->UpdateResourceImmediate(); for (int32 i = 0; i < CK->GetNumMaterials(); ++i) if (CK->GetMaterial(i) && CK->GetMaterial(i)->GetName().Contains(TEXT("DashScreen"))) CK->CreateDynamicMaterialInstance(i)->SetTextureParameterValue(TEXT("Mirror"), DashRT);
	CabinFill = NewObject<UPointLightComponent>(this); CabinFill->SetupAttachment(Body); CabinFill->RegisterComponent(); CabinFill->SetRelativeLocation(FVector(-26, 2, 126)); CabinFill->SetIntensityUnits(ELightUnits::Candelas); CabinFill->SetIntensity(5.5f); CabinFill->SetAttenuationRadius(220); CabinFill->SetSourceRadius(30); CabinFill->SetSpecularScale(.25f); CabinFill->SetLightColor(FLinearColor(1, .86f, .70f)); CabinFill->SetCastShadows(false); CabinFill->SetVisibility(false);
	if (auto* RT = NewObject<UTextureRenderTarget2D>(this)) { RT->InitCustomFormat(384, 120, PF_B8G8R8A8, false); RT->UpdateResourceImmediate(); Mirror = NewObject<USceneCaptureComponent2D>(this); Mirror->SetupAttachment(Body); Mirror->RegisterComponent(); Mirror->SetRelativeLocationAndRotation(FVector(-205, 0, 118), FRotator(-3, 180, 0)); Mirror->TextureTarget = RT; Mirror->FOVAngle = 44; Mirror->bCaptureEveryFrame = false; Mirror->bCaptureOnMovement = false; Mirror->CaptureSource = SCS_FinalColorLDR; Mirror->MaxViewDistanceOverride = 25000; Mirror->ShowFlags.SetLumenGlobalIllumination(false); Mirror->ShowFlags.SetLumenReflections(false); Mirror->ShowFlags.SetMotionBlur(false); Mirror->ShowFlags.SetVolumetricFog(false); Mirror->ShowFlags.SetInstancedGrass(false); Mirror->ShowFlags.SetDynamicShadows(false); Mirror->ShowFlags.SetTemporalAA(false); Mirror->ShowFlags.SetAntiAliasing(false); Mirror->ShowFlags.SetBloom(false); Mirror->ShowFlags.SetAmbientOcclusion(false);
		if (auto* D = MG->CreateDynamicMaterialInstance(0)) D->SetTextureParameterValue(TEXT("Mirror"), RT); }
	for (int32 s = -1; s <= 1; s += 2) { auto* L = NewObject<USpotLightComponent>(this); L->SetupAttachment(Body); L->RegisterComponent(); L->SetRelativeLocationAndRotation(FVector(212, s * 60, 70), FRotator(-4, s * 3, 0)); L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(160); L->SetAttenuationRadius(5000); L->SetOuterConeAngle(32); L->SetInnerConeAngle(8); L->SetLightColor(FLinearColor(1, .93f, .82f)); L->SetCastShadows(false); Heads.Add(L); }
	for (TActorIterator<ARallyFX> It(GetWorld()); It; ++It) FX = *It; if (!FX) FX = GetWorld()->SpawnActor<ARallyFX>();
	Audio->Start(); SetCam(ERallyCam::Chase);
}
void ARallyCar::SetInput(const FRallyInput& In) { FScopeLock L(&Lock); const int32 S = Input.Shift; Input = In; if (In.Shift) PendingShift = In.Shift; }
FRallyState ARallyCar::State() const { FScopeLock L(&Lock); return Snap; }
FVector ARallyCar::VelocityMS() const { return Hull->GetPhysicsLinearVelocity() * .01; }

void ARallyCar::AsyncPhysicsTickActor(float Dt, float SimTime)
{
	Super::AsyncPhysicsTickActor(Dt, SimTime); FBodyInstanceAsyncPhysicsTickHandle H = Hull->GetBodyInstanceAsyncPhysicsTickHandle(); if (!H.IsValid()) return;
	FRallyInput In; FRallyHealth Hp; { FScopeLock L(&Lock); In = Input; In.Shift = PendingShift; PendingShift = 0; Hp = SnapHp; }
	const FQuat R(H->R()); const FVector X = (FVector(H->X()) + R.RotateVector(FVector(0, 0, Sim.T.CGz * 100))) * .01, V = FVector(H->V()) * .01, W(H->W()); FVector F, T;
	if (!bPlaced || !bBody || X.ContainsNaN() || X.Z < FRallyStage::Get().Height(X.X, X.Y) - 1.5) return;                                    // not on the stage yet, or mid-teleport
	{	// a teleport reaches this thread a few steps late; start afresh only once the body is there, or the car would be tracked from its old place on the road
		FScopeLock L(&Lock); if (bResetSim) { if (FVector::DistSquared(X, ResetAt) > 9 && ++ResetWait < 60) return; Sim.Reset(); bResetSim = false; }
	}
	Sim.Step(Dt, X, R, V, W, In, Hp, F, T); const FRallyTune& Tn = Sim.T; const FVector Tl = R.UnrotateVector(T);
	H->SetV((V + F * (Dt / Tn.Mass)) * 100); H->SetW(W + R.RotateVector(FVector(Tl.X / Tn.Ixx, Tl.Y / Tn.Iyy, Tl.Z / Tn.Izz)) * Dt);      // Chaos reorders its principal axes, so spin is integrated with our own inertia
	FScopeLock L(&Lock); Snap = Sim.S; SnapV = V; SnapOm = W;
}
void ARallyCar::PlaceAt(float Dist, float Lateral, float Yaw)
{
	const FRallyStage& St = FRallyStage::Get(); const FVector P = St.PointAt(Dist), T = Yaw > -900 ? FRotator(0, Yaw, 0).Vector() : St.TangentAt(Dist); const FVector R = FVector::CrossProduct(FVector::UpVector, T).GetSafeNormal(); FVector Q = P + R * Lateral; Q.Z = St.Height(Q.X, Q.Y) + .03;
	const FRotator Rot = FRotationMatrix::MakeFromXZ(T, St.Normal(Q.X, Q.Y)).Rotator(); SetActorLocationAndRotation(Q * 100, Rot, false, nullptr, ETeleportType::ResetPhysics); Hull->SetPhysicsLinearVelocity(FVector::ZeroVector); Hull->SetPhysicsAngularVelocityInRadians(FVector::ZeroVector);
	{ FScopeLock L(&Lock); bResetSim = true; ResetAt = Q; ResetWait = 0; Snap = FRallyState(); Snap.Dist = Dist; } CamDir = T; LookReset(); CamP = GetActorLocation() - T * 600 + FVector(0, 0, 220); PrevV = FVector::ZeroVector; PrevAir = 0; Crash.Time = GetWorld()->GetTimeSeconds(); Crash.Dv = 0; bPlaced = true;
}
void ARallyCar::Repair()
{
	Health = FRallyHealth(); Structure = 1; bRetired = false; DirtLevel = .35f; { FScopeLock L(&Lock); SnapHp = Health; }
	for (int32 i = 0; i < Panels.Num(); ++i) { FCarPanel& P = Panels[i]; P.S = Fresh[i]; P.Hurt = 0; P.bRest = false; if (P.bOff) { P.bOff = false; P.Mesh->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale); } P.Mesh->SetRelativeTransform(FTransform::Identity); Upload(P); }
	for (auto& M : Paint) { M->SetScalarParameterValue(TEXT("Crack"), 0); } Lamps->SetVisibility(true); if (FX) { FX->Clear(); FX->Restore(); }
}
// ------------------------------------------------------------------------------------------------ damage
void ARallyCar::OnHit(UPrimitiveComponent*, AActor* O, UPrimitiveComponent* OC, FVector Imp, const FHitResult& H)
{
	if (GetWorld()->GetTimeSeconds() - Crash.Time < .12 || !bPlaced) return; ApplyHit(Imp.Size() / (Sim.T.Mass * 100), H.ImpactPoint, H.ImpactNormal);
}
void ARallyCar::ApplyHit(float Dv, const FVector& WP, const FVector& WN)
{
	if (Dv < .9f) return; UE_LOG(LogTemp, Display, TEXT("RALLY hit %.1f m/s at %s"), Dv, *Hull->GetComponentTransform().InverseTransformPosition(WP).ToCompactString()); const FTransform X = Hull->GetComponentTransform(); const FVector L = X.InverseTransformPosition(WP); FVector D = X.InverseTransformVectorNoScale(WN).GetSafeNormal(); if ((D | (FVector(0, 0, 60) - L)) < 0) D = -D;
	const double Now = GetWorld()->GetTimeSeconds(); Crash = { Dv, L, Now }; Shake = FMath::Min(1.6f, Shake + Dv * .13f); Audio->Impact = FMath::Clamp(.28f + Dv * .085f, 0.f, 1.5f);
	const float Depth = FMath::Clamp((Dv - .8f) * 2.3f, 0.f, 26.f), Rad = 26 + Dv * 4.2f, E = FMath::Max(0.f, Dv - 2.2f); FRandomStream Rs(GetUniqueID() + int32(Now * 1000));
	for (FCarPanel& P : Panels)
	{
		if (P.bOff) continue; Dent(P, L, D, Depth, Rad); if (P.Toughness <= 0) continue; const float Near = 1 - FMath::Clamp((FVector::Dist(P.Center, L) - 45) / 95, 0.f, 1.f); P.Hurt += Dv * Near; if (P.Name == "wing" && L.Z > 125) P.Hurt += Dv;
		if (P.Hurt > P.Toughness) Detach(P, X.TransformVectorNoScale(D) * Dv * 40);
	}
	// what the hit broke, by where it landed
	const float Front = FMath::Clamp((L.X - 90) / 70, 0.f, 1.f), Rear = FMath::Clamp((-L.X - 120) / 60, 0.f, 1.f), Low = FMath::Clamp((70 - L.Z) / 40, 0.f, 1.f); auto Hurt = [](float& V, float A, float Floor) { V = FMath::Max(Floor, V - FMath::Max(A, 0.f)); };
	Hurt(Health.Cooling, E * .045f * Front, .0f); Hurt(Health.Engine, E * .018f * Front, .12f); Hurt(Health.Turbo, E * .020f * Front, .2f); Hurt(Health.Gearbox, E * .016f * (Low * .6f + Rear), .15f); Hurt(Health.Brakes, E * .008f, .35f); Hurt(Structure, FMath::Max(0.f, Dv - 5) * .026f, 0.f);
	for (int32 i = 0; i < 4; ++i)
	{
		const FVector Hub((i < 2 ? 129 : -128), (i & 1) ? 88 : -88, 33); const float N = 1 - FMath::Clamp((FVector::Dist(Hub, L) - 25) / 65, 0.f, 1.f); if (N <= 0) continue;
		Hurt(Health.Susp[i], E * .055f * N, .1f); if (i < 2) Hurt(Health.Steering, E * .032f * N, .25f); Health.Toe[i] = FMath::Clamp(Health.Toe[i] + E * .0045f * N * (Rs.FRand() > .5f ? 1 : -1), -.075f, .075f); if (Health.Tyre[i] >= 1 && E * N > 3.5f && Rs.FRand() < E * N * .055f) Health.Tyre[i] = 0;
	}
	if (L.X > 170 && Dv > 7) Lamps->SetVisibility(false); if (Dv > 4.5f && (L.Z > 85 || Dv > 9)) for (auto& M : Paint) M->SetScalarParameterValue(TEXT("Crack"), 1);
	if (Dv > 21 || Structure <= 0) bRetired = true; { FScopeLock Lk(&Lock); SnapHp = Health; }
	if (FX) for (int32 i = 0; i < FMath::Min(26, int32(Dv * 3)); ++i) { FX->Stone(WP, GetVelocity() * .5f + FMath::VRand() * 260 + FVector(0, 0, 200), Rs.FRandRange(2.f, 5.f)); if (i % 3 == 0) FX->Dust(WP, FMath::VRand() * 160, 45, .4f, 1.4f); }
}
void ARallyCar::Dent(FCarPanel& P, const FVector& L, const FVector& D, float Depth, float Rad)
{
	if (Depth <= .2f || FVector::Dist(P.Mesh->Bounds.Origin, Hull->GetComponentTransform().TransformPosition(L)) > P.Mesh->Bounds.SphereRadius + Rad) return; bool bAny = false;
	for (auto& S : P.S)
	{
		TArray<FVector> Old, New; TArray<bool> Hot; Hot.Init(false, S.Welds); auto Norm = [&](TArray<FVector>& O) { O.Init(FVector::ZeroVector, S.Welds); for (int32 i = 0; i + 2 < S.I.Num(); i += 3) { const int32 a = S.I[i], b = S.I[i + 1], c = S.I[i + 2]; const FVector N = (S.V[c] - S.V[a]) ^ (S.V[b] - S.V[a]); O[S.Weld[a]] += N; O[S.Weld[b]] += N; O[S.Weld[c]] += N; } for (auto& N : O) N = N.GetSafeNormal(); };
		bool bHit = false; for (const FVector& V : S.V) if (FVector::DistSquared(V, L) < Rad * Rad) { bHit = true; break; } if (!bHit) continue; Norm(Old);
		for (int32 i = 0; i < S.V.Num(); ++i)
		{
			const float Q = FVector::DistSquared(S.V[i], L) / (Rad * Rad); if (Q >= 1) continue; const float W = FMath::Square(1 - Q); const FVector P0 = S.V0[i];
			const FVector J(HashN(P0, 9), HashN(P0 + FVector(40, 9, 3), 9), HashN(P0 + FVector(7, 60, 21), 9)); FVector M = S.V[i] + D * Depth * W * (.72f + .75f * HashN(P0, 17)) + J * Depth * .42f * W;                            // push in, then crumple
			M = P0 + (M - P0).GetClampedToMaxSize(34); S.V[i] = M; S.C[i].R = FMath::Min(255, S.C[i].R + int32(W * Depth * 15)); Hot[S.Weld[i]] = true;
		}
		Norm(New); for (int32 i = 0; i < S.V.Num(); ++i) { const int32 w = S.Weld[i]; const FVector Dn = New[w] - Old[w]; if (Dn.SizeSquared() > 1e-6) S.N[i] = (S.N[i] + Dn * ((S.N[i] | Old[w]) < 0 ? -1.f : 1.f)).GetSafeNormal(); } bAny = true;
	}
	if (bAny) Upload(P);
}
void ARallyCar::Upload(FCarPanel& P) { for (int32 s = 0; s < P.S.Num(); ++s) P.Mesh->UpdateMeshSection(s, P.S[s].V, P.S[s].N, P.S[s].UV, P.S[s].C, P.S[s].T); }
void ARallyCar::Detach(FCarPanel& P, const FVector& Kick)
{
	P.bOff = true; P.OffT = 0; P.bRest = false; P.Mesh->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform); P.Vel = GetVelocity() * .82f + Kick + FVector(0, 0, 230) + FMath::VRand() * 90; P.Spin = FMath::VRand() * FMath::FRandRange(2.f, 7.f);
	if (P.Name == "wing") Sim.T.Down = .35f; UE_LOG(LogTemp, Display, TEXT("Rally: lost %s"), *P.Name.ToString());
}
// ------------------------------------------------------------------------------------------------ per frame
/** The engine blends the car between physics steps only if it is shown further back in time than the newest finished step, which is one frame old.
	Its fixed 2 steps (17 ms) is too little below 60 fps: the car then snaps to whole steps and car and camera judder. So the delay follows the real frame time. */
void ARallyCar::SmoothPhysics(float Dt)
{
	static const auto* Old = IConsoleManager::Get().FindConsoleVariable(TEXT("rally.OldInterp")); const float D = FMath::Min(Dt, .1f), K = 1 - FMath::Exp(-D * 2); FrameAvg += (D - FrameAvg) * K; FrameDev += (FMath::Abs(D - FrameAvg) - FrameDev) * K;
	FPhysScene* Ps = GetWorld()->GetPhysicsScene(); if (!Ps || !Ps->GetSolver()) return; const float Step = Ps->GetSolver()->GetAsyncDeltaTime(); if (Step <= 0) return;
	Ps->GetSolver()->SetAsyncInterpolationMultiplier(Old && Old->GetInt() ? 2.f : FMath::Clamp((FrameAvg + FrameDev * 2.5f) / Step + 1, 2.f, 10.f));
}
static TAutoConsoleVariable<int32> CVarOldInterp(TEXT("rally.OldInterp"), 0, TEXT("1 = engine's fixed physics delay, for comparison"));
void ARallyCar::Tick(float Dt)
{
	Super::Tick(Dt); SmoothPhysics(Dt); PrepBody(); if (!bPlaced) return; const FRallyState S = State(); const FVector V = VelocityMS(); const float Sp = V.Size();
	const FVector Acc = (V - PrevV) / FMath::Max(Dt, .004f); PrevV = V; const float K = FMath::Min(1.f, Dt * 7); LatG += (FMath::Clamp(float(Acc | GetActorRightVector()), -14.f, 14.f) - LatG) * K; LonG += (FMath::Clamp(float(Acc | GetActorForwardVector()), -14.f, 14.f) - LonG) * K;
	if (PrevAir > .22f && S.AirTime <= 0) { const float H = FMath::Clamp(PrevAir, 0.f, 1.5f); Shake += H * .9f; Audio->Impact = .25f + H * .5f; if (PrevAir > .75f) { for (int i = 0; i < 4; ++i) Health.Susp[i] = FMath::Max(.1f, Health.Susp[i] - (PrevAir - .75f) * .22f); FScopeLock L(&Lock); SnapHp = Health; } for (int i = 0; FX && i < 14; ++i) FX->Dust(GetActorLocation() + FMath::VRand() * 110, GetVelocity() * .3f + FMath::VRand() * 200, 70, .45f, 1.8f); } PrevAir = S.AirTime;
	if (Health.Cooling < .55f && Sp > 1) { Health.Engine = FMath::Max(.12f, Health.Engine - Dt * (.55f - Health.Cooling) * .006f); FScopeLock L(&Lock); SnapHp = Health; }                                 // a holed radiator slowly cooks the engine
	if (FX && Cam != ERallyCam::Menu) { FVector At; if (const float Kg = FX->Knock(Hull->GetComponentTransform(), V * 100, At)) { Hull->SetPhysicsLinearVelocity(Hull->GetPhysicsLinearVelocity() * (1 - FMath::Min(Kg, 40.f) / 1300 * .8f)); ApplyHit(FMath::Min(4.5f, .9f + Sp * Kg * .0045f), At, -V.GetSafeNormal()); } }
	DirtLevel = FMath::Min(1.f, DirtLevel + Dt * Sp * .00012f); for (auto& M : Paint) M->SetScalarParameterValue(TEXT("Dirt"), DirtLevel);
	UpdateVisuals(Dt); UpdateFX(Dt); UpdateCamera(Dt); UpdateAudio();
}
void ARallyCar::UpdateVisuals(float Dt)
{
	const FRallyState S = State(); const FRallyTune& T = Sim.T; const FTransform X = Hull->GetComponentTransform(); const FVector Com = X.TransformPosition(FVector(0, 0, T.CGz * 100)) * .01; const float Sp = VelocityMS().Size(); float Brk; { FScopeLock L(&Lock); Brk = Input.Brake; }
	for (int32 i = 0; i < 4; ++i)
	{
		float Len; FVector P, N; FSurface Sf; FRallySim::Contact(T, i, Com, X.GetRotation(), S.TrackIdx, Len, P, N, Sf); SpinA[i] = FMath::Fmod(SpinA[i] + S.W[i].Omega * Dt, 2 * PI); const bool R = i & 1; const float Flat = 1 - Health.Tyre[i];
		FVector L = FRallySim::HubLocal(T, i, Len) * 100 + FVector(0, 0, T.CGz * 100 - Flat * 4.5f); const float Camber = (R ? 1 : -1) * (1.2f + (1 - Health.Susp[i]) * 9.f); const FQuat St = FQuat(FVector::UpVector, S.W[i].Steer), Cb(FVector::ForwardVector, FMath::DegreesToRadians(Camber)), Side(FVector::UpVector, R ? PI : 0);
		Wheels[i]->SetRelativeLocationAndRotation(L, St * Cb * FQuat(FVector::RightVector, SpinA[i]) * Side); Brakes[i]->SetRelativeLocationAndRotation(L, St * Cb * Side);
	}
	for (FCarPanel& P : Panels)
	{
		if (!P.bOff)
		{	// damaged panels work loose and flap before they go
			const float Loose = P.Toughness > 0 ? FMath::Clamp((P.Hurt / P.Toughness - .45f) / .55f, 0.f, 1.f) : 0; if (Loose <= 0) continue; const float Tm = GetWorld()->GetTimeSeconds(), Fl = Loose * FMath::Min(Sp / 18, 1.4f) * (.6f + .4f * FMath::Sin(Tm * 31 + P.Center.X));
			FRotator R(0, 0, 0); if (P.Name == "bonnet") R.Pitch = Fl * 16; else if (P.Name == "bumper_f" || P.Name == "bumper_r") R = FRotator(-Loose * 2, 0, Loose * 5 + Fl * 2.5f); else if (P.Name == "wing") R = FRotator(-Fl * 5, 0, Loose * 6); else R = FRotator(0, (P.Center.Y > 0 ? 1 : -1) * Fl * 7, 0); const FQuat Q(R); P.Mesh->SetRelativeLocationAndRotation(P.Hinge - Q.RotateVector(P.Hinge), Q);
		}
		else if (!P.bRest)
		{
			P.OffT += Dt; P.Vel.Z -= 981 * Dt; const FVector C = P.Mesh->GetComponentTransform().TransformPosition(P.Center); FVector N = C + P.Vel * Dt; const float W = P.Spin.Size(); const FQuat Q = FQuat(P.Spin / FMath::Max(W, .01f), W * Dt) * P.Mesh->GetComponentQuat(); const float G = FRallyStage::Get().Height(N.X * .01, N.Y * .01) * 100 + 14;
			if (N.Z < G) { N.Z = G; P.Vel = FVector(P.Vel.X * .72f, P.Vel.Y * .72f, FMath::Abs(P.Vel.Z) * .3f); P.Spin *= .6f; if (P.Vel.Size() < 70) P.bRest = true; } P.Mesh->SetWorldLocationAndRotation(N - Q.RotateVector(P.Center), Q);
		}
	}
	const float SwayR = FMath::Clamp(LatG * .10f, -1.2f, 1.2f), SwayP = FMath::Clamp(LonG * .06f, -.8f, .8f); Body->SetRelativeRotation(FRotator(SwayP, 0, -SwayR));
	Steering->SetRelativeRotation((FQuat(FRotator(-20, 0, 0)) * FQuat(FVector::ForwardVector, -S.Steer / T.MaxSteer * 1.75f)).Rotator());
	if (TailMat) TailMat->SetScalarParameterValue(TEXT("Glow"), Brk > .05f ? 26 : 3.5f); for (auto& L : Heads) L->SetVisibility(Lamps->IsVisible());
	if (Cam == ERallyCam::Cockpit)
	{
		if (MirrorTick % 3 == 0) { FDashData D; D.Rpm = S.Rpm; D.Boost = S.Boost * 1.5f; D.Brake = Brk; D.Water = 91 + (1 - Health.Cooling) * 38; D.Km = FMath::Max(0.f, S.Dist) * .001f; D.Tyre = (Health.Tyre[0] + Health.Tyre[1] + Health.Tyre[2] + Health.Tyre[3]) * .25f; D.SteerHp = Health.Steering; D.EngineHp = Health.Engine; D.Gear = S.Gear; D.Speed = FMath::RoundToInt(Sp * 3.6f); D.Time = StageTime; DrawDash(DashRT, D); }
		if (Mirror && (++MirrorTick % 5) == 0) Mirror->CaptureScene();
	}
}
void ARallyCar::UpdateFX(float Dt)
{
	if (!FX || Dt > .2f) return; const FRallyState S = State(); const FVector V = GetVelocity(), F = GetActorForwardVector(); const float Sp = V.Size() * .01f;
	for (int32 i = 0; i < 4; ++i)
	{
		const FWheelState& W = S.W[i]; if (!W.bGround) continue; const float Sl = FMath::Clamp(W.Slide, 0.f, 2.5f), Rate = (Sp > 4 ? FMath::Clamp(Sp / 26, 0.f, 1.4f) * (i < 2 ? 9 : 30) : 0) + Sl * (W.bRoad ? 24 : 12); Emit[i] += Rate * Dt; const FVector P = W.Contact * 100;
		const float Spin = FMath::Clamp(W.Omega * Sim.T.Radius - Sp, 0.f, 12.f);
		while (Emit[i] > 1) { Emit[i] -= 1; FX->Dust(P + FVector(FMath::FRandRange(-18.f, 18.f), FMath::FRandRange(-18.f, 18.f), 14) - V * FMath::FRand() * Dt, V * .52f - F * Spin * 40 + FVector(FMath::FRandRange(-70.f, 70.f), FMath::FRandRange(-70.f, 70.f), FMath::FRandRange(30.f, 130.f)), FMath::FRandRange(60.f, 115.f) * (1 + Sl * .25f), (W.bRoad ? .75f : .28f) * FMath::Clamp(.45f + Sl * .4f + Sp / 60, 0.f, 1.1f), FMath::FRandRange(1.5f, 3.4f)); }
		if (Sp > 5 || Sl > .5f) { const float St = (Sp * .45f + Sl * 26 + Spin * 5) * W.Loose * (i < 2 ? .45f : 1.f) * Dt; for (int32 k = FMath::FloorToInt(St + FMath::FRand()); k > 0; --k) { const float Up = FMath::FRandRange(.12f, .55f), Pw = (Sp * .22f + Sl * 2.6f + Spin * .8f) * 100 * FMath::FRandRange(.5f, 1.1f); FX->Stone(P + FVector(0, 0, 6), V * .55f + (-F * (1 - Up) + FVector(0, 0, Up)) * Pw + GetActorRightVector() * (((i & 1) ? 1 : -1) * FMath::FRandRange(-40.f, 160.f)), FMath::FRandRange(1.3f, 4.6f)); } }
	}
	SteamT -= Dt; if (Health.Cooling < .55f && SteamT < 0) { SteamT = .07f; FX->Dust(GetActorTransform().TransformPosition(FVector(150, FMath::FRandRange(-40.f, 40.f), 92)), V * .8f + FVector(0, 0, 160), 40, FMath::Lerp(.55f, .12f, Health.Cooling / .55f), 1.5f, 1); }
}
void ARallyCar::UpdateAudio()
{
	const FRallyState S = State(); float Sl = 0; int32 G = 0; float Lo = 0; for (auto& W : S.W) { Sl += FMath::Min(W.Slide, 1.5f) * .3f; G += W.bGround; Lo += W.Loose * .25f; }
	Audio->Rpm = S.Rpm; Audio->Load = S.Load; Audio->Boost = S.Boost; Audio->Slide = FMath::Min(Sl, 1.2f); Audio->Speed = VelocityMS().Size(); Audio->Ground = G / 4.f; Audio->Loose = .4f + Lo * .8f; Audio->Inside = Cam == ERallyCam::Cockpit ? 1 : 0; Audio->Damage = 1 - Health.Engine; Audio->Flat = 1 - FMath::Min(FMath::Min(Health.Tyre[0], Health.Tyre[1]), FMath::Min(Health.Tyre[2], Health.Tyre[3])); Audio->Master = bAudioOn ? Vol * (Cam == ERallyCam::Menu ? (bTv ? .75f : .25f) : 1) : 0; if (S.Gear != LastGear) { LastGear = S.Gear; Audio->Shift = Audio->Shift + 1; }
}
void ARallyCar::SetCam(ERallyCam C, bool bCut)
{
	LookReset(); Cam = C; const bool In = C == ERallyCam::Cockpit; for (auto& I : Inside) I->SetVisibility(In); if (CabinFill) CabinFill->SetVisibility(In); for (auto& M : Paint) if (M) { M->SetScalarParameterValue(TEXT("Coat"), In ? .06f : 1.f); M->SetScalarParameterValue(TEXT("Lift"), In ? .16f : 0.f); }
	for (auto& P : Panels) { const bool bKeep = P.Name == "bonnet" || P.Name == "fender_l" || P.Name == "fender_r"; P.Mesh->SetOwnerNoSee(In && !bKeep && !P.bOff); } Chassis->SetOwnerNoSee(In); Lamps->SetOwnerNoSee(In);
	if (bCut) { CamDir = GetActorForwardVector(); CamP = GetActorLocation() - CamDir * 550 + FVector(0, 0, 200); }
}
void ARallyCar::Look(float Yaw, float Pitch, float Notches, bool bStick, float Dt)
{
	if (Notches != 0) ZoomTo = FMath::Clamp(ZoomTo * FMath::Pow(.88f, Notches), .5f, 2.f);
	Nudge = Nudge * FMath::Exp(-Dt * 5) + FVector2D(Yaw, Pitch); if (Yaw == 0 && Pitch == 0) return;
	if (!bLooking && !bStick && Nudge.Size() < 2.5f) return;                      // a knocked mouse shouldn't swing the view
	bLooking = true; LookIdle = 0; LookRet = 0; LookTo.X += Yaw; LookTo.Y = FMath::Clamp(LookTo.Y + Pitch, -75., 45.);
	if (Cam == ERallyCam::Cockpit) LookTo = FVector2D(FMath::Clamp(LookTo.X, -80., 80.), FMath::Clamp(LookTo.Y, -35., 25.)); else if (Cam == ERallyCam::Bonnet) LookTo = FVector2D(FMath::Clamp(LookTo.X, -100., 100.), FMath::Clamp(LookTo.Y, -20., 40.));
}
/** critically damped spring: gathers speed, trails the target and settles without overshoot, the same at any frame rate */
template <typename T> static T Swing(T X, const T To, T& V, float Lag, float Dt) { const float W = 2 / FMath::Max(Lag, .01f), E = FMath::Exp(-W * Dt); const T D = X - To, K = (V + D * W) * Dt; V = (V - K * W) * E; return To + (D + K) * E; }
void ARallyCar::LookUpdate(float Dt, float Speed)
{
	Zoom = Swing(Zoom, ZoomTo, ZoomVel, LookLag * 1.2f, Dt); if (!bLooking) return; if (bLookBack) { LookReset(); return; }
	LookIdle += Dt; const float Q = FMath::Clamp((Speed - 3) / 14, 0.f, 1.f);      // 0 at walking pace, 1 from 60 km/h: the faster, the sooner and quicker it comes back
	if (Speed < 2.5f || LookIdle < FMath::Lerp(1.5f, .6f, Q)) LookRet = 0;
	else
	{	// take the short way home
		if (LookRet == 0) { const float Turns = 360 * FMath::RoundToFloat(LookTo.X / 360); LookTo.X -= Turns; LookYaw -= Turns; }
		LookRet = FMath::Min(1.f, LookRet + Dt * 1.8f); LookTo *= FMath::Exp(-Dt * FMath::Lerp(2.4f, 5.f, Q) * LookRet * LookRet);
	}
	const FVector2D L = Swing(FVector2D(LookYaw, LookPitch), LookTo, LookVel, LookLag * (Cam == ERallyCam::Cockpit || Cam == ERallyCam::Bonnet ? .7f : 1.f), Dt); LookYaw = L.X; LookPitch = L.Y;
	if (LookRet > 0 && L.Size() < .1f && LookTo.Size() < .1f) LookReset();
}
/** swing the chase view round the car by the look angles; with no look and no zoom it leaves the view as it was */
void ARallyCar::OrbitView(FVector& P, FRotator& R, const FVector& Lc, const FVector& Ahead, float Dt)
{
	const float K = FMath::SmoothStep(0.f, 1.f, float(FMath::Max(FMath::Abs(FRotator::NormalizeAxis(LookYaw)) / 45.f, FMath::Abs(LookPitch) / 25.f))); if (!bLooking && FMath::Abs(Zoom - 1) < .002f) { LookClear = 1; return; }
	const FVector Piv = Lc + FVector(0, 0, 70), B = P - Piv; const float D = B.Size() * Zoom, El = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(B.Z / B.Size(), -1., 1.)));
	LookTo.Y = FMath::Clamp(LookTo.Y, double(El - 80), double(El + 5)); LookPitch = FMath::Clamp(LookPitch, El - 80, El + 5); const FVector Dir = FRotator(El - LookPitch, B.Rotation().Yaw + LookYaw, 0).Vector(); P = Piv + Dir * D;
	float Free = 1; const FRallyStage& St = FRallyStage::Get(); FCollisionQueryParams Qp(NAME_None, true, this); FHitResult H;
	if (GetWorld()->SweepSingleByObjectType(H, Piv + Dir * 150, P, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(18), Qp)) Free = FMath::Clamp((150 + H.Distance - 10) / D, .3f, 1.f);
	for (int32 i = 1; i <= 16; ++i) { const float T = i / 16.f; const FVector X = Piv + Dir * D * T; if (T * D > 220 && X.Z < St.Height(X.X * .01, X.Y * .01) * 100 + 25) { Free = FMath::Min(Free, FMath::Max(.3f, T - 1 / 16.f)); break; } }
	LookClear = FMath::FInterpTo(LookClear, Free, Dt, Free < LookClear ? 14 : 3); P = Piv + Dir * D * FMath::Lerp(1.f, LookClear, K); P.Z = FMath::Max(P.Z, St.Height(P.X * .01, P.Y * .01) * 100 + FMath::Lerp(60.f, 32.f, K));
	const float Roll = R.Roll; R = (FMath::Lerp(Ahead, Lc + FVector(0, 0, 60), K) - P).Rotation(); R.Roll = Roll;
}
bool ARallyCar::FilmView(FVector& P, FRotator& R, float& F, float Dt)
{
	auto& Pp = Camera->PostProcessSettings; const bool bOn = Film.Kind > 0 && Cam == ERallyCam::Menu; Pp.bOverride_DepthOfFieldFstop = Pp.bOverride_DepthOfFieldFocalDistance = bOn && Film.Stop > 0; if (!bOn) return false;
	const FTransform X = Hull->GetComponentTransform(); const FRallyStage& St = FRallyStage::Get(); const float U = FMath::Clamp(Film.T / Film.Dur, 0.f, 1.2f), Tm = GetWorld()->GetTimeSeconds(); Film.T += Dt; const FVector C = FMath::Lerp(Film.A, Film.B, U); FVector At; float Roll = 0;
	if (Film.Kind == 1)
	{	// the mount gives a little, so the car moves in the frame
		Film.Q = Film.bNew ? X.GetRotation() : FMath::QInterpTo(Film.Q, X.GetRotation(), Dt, 9); const FTransform M(Film.Q, X.GetLocation()); const float Az = FMath::DegreesToRadians(C.X); const float Bz = FMath::Clamp(VelocityMS().Size() / 30, 0.f, 1.f) * .7f;
		P = M.TransformPosition(FVector(FMath::Cos(Az) * C.Y, FMath::Sin(Az) * C.Y, C.Z)) + FVector(FMath::PerlinNoise1D(Tm * 9), FMath::PerlinNoise1D(Tm * 10 + 30), FMath::PerlinNoise1D(Tm * 12 + 70)) * Bz; At = M.TransformPosition(Film.Look); Roll = M.Rotator().Roll * .6f;
		P.Z = FMath::Max(P.Z, St.Height(P.X * .01, P.Y * .01) * 100 + 14);
	}
	else
	{
		const float D = State().Dist; if (Film.bNew || FMath::Abs(D - Film.Dist) > 8) Film.Dist = D; Film.Dist += VelocityMS().Size() * Dt; Film.Dist += (D - Film.Dist) * (1 - FMath::Exp(-Dt * 1.5f));
		const float S0 = Film.Dist + C.X; FVector T = St.TangentAt(S0), Q = St.PointAt(S0) + FVector::CrossProduct(FVector::UpVector, T).GetSafeNormal() * C.Y; Q.Z = FMath::Max(double(St.PointAt(S0).Z) + C.Z, St.Height(Q.X, Q.Y) + .5); Q *= 100;
		Film.Pt = Film.bNew ? Q : Film.Pt + VelocityMS() * 100 * Dt + (Q - Film.Pt - VelocityMS() * 100 * Dt) * (1 - FMath::Exp(-Dt * 4)); P = Film.Pt; At = X.GetLocation() + Film.Look;
	}
	Film.bNew = false; R = (At - P).Rotation(); R.Roll = Roll; F = FMath::Lerp(Film.Fov0, Film.Fov1, U); Pp.DepthOfFieldFstop = Film.Stop; Pp.DepthOfFieldFocalDistance = FVector::Dist(P, At); return true;
}
void ARallyCar::UpdateCamera(float Dt)
{
	const FRallyState S = State(); const FTransform X = Hull->GetComponentTransform(); const FVector V = VelocityMS(), Fw = X.GetUnitAxis(EAxis::X), Lc = X.GetLocation(); const float Sp = V.Size(), Tm = GetWorld()->GetTimeSeconds(); LookUpdate(Dt, Sp); Shake = FMath::Max(0.f, Shake - Dt * (1.4f + Shake * 2)); FVector P; FRotator R; float F = 70;
	const float Buzz = (S.AirTime > 0 ? .1f : 1.f) * FMath::Clamp(Sp / 40, 0.f, 1.f); const FVector Sh(FMath::PerlinNoise1D(Tm * 17), FMath::PerlinNoise1D(Tm * 19 + 40), FMath::PerlinNoise1D(Tm * 23 + 90));
	if (Cam == ERallyCam::Menu) { P = MenuCam.GetLocation() + FVector(0, 0, 3 * FMath::Sin(Tm * .4f)); R = MenuCam.Rotator() + FRotator(.12f * FMath::Sin(Tm * .31f), .25f * FMath::Sin(Tm * .23f), 0); F = 56; if (bTv) { P = MenuCam.GetLocation(); R = (Lc + FVector(0, 0, 30) - P).Rotation() + FRotator(.10f * FMath::Sin(Tm * 2.1f), .14f * FMath::Sin(Tm * 1.7f), 0); F = TvFov; } }
	else if (Cam == ERallyCam::Orbit) { OrbitT += Dt * .28f; P = Lc + FVector(FMath::Cos(OrbitT) * 620, FMath::Sin(OrbitT) * 620, 190); P.Z = FMath::Max(P.Z, FRallyStage::Get().Height(P.X * .01, P.Y * .01) * 100 + 70); R = (Lc + FVector(0, 0, 70) - P).Rotation(); F = 52; }
	else if (Cam == ERallyCam::Cockpit) { const FVector L(-42 - LonG * .45f, -36 - LatG * .38f, 110.5f + Sh.Z * Buzz * .9f + Shake * Sh.X * 5); const FTransform B = Body->GetComponentTransform(); P = B.TransformPosition(L); R = (B.GetRotation() * FQuat(FRotator(-1.f + Sh.X * Buzz * .35f + LookPitch, bLookBack ? 180.f : 3.f + S.Steer * 9 + LookYaw, -LatG * .10f + Sh.Y * (Buzz * .3f + Shake * 3)))).Rotator(); F = CockpitFov + Sp * .10f; }
	else if (Cam == ERallyCam::Bonnet) { P = X.TransformPosition(FVector(72, 0, 122 + Sh.Z * Buzz * .8f)); R = (X.GetRotation() * FQuat(FRotator(-4 + Sh.X * Buzz * .4f + LookPitch, bLookBack ? 180.f : LookYaw, Sh.Y * Shake * 3))).Rotator(); F = 76 + Sp * .22f; }
	else
	{	// chase: follows the direction of travel, so slides show the side of the car
		const bool Hi = Cam == ERallyCam::High; FVector D = Sp > 4 ? FMath::Lerp(Fw, V.GetSafeNormal(), FMath::Clamp((Sp - 4) / 10, 0.f, .52f)) : Fw; if ((V | Fw) < -2) D = Fw; D.Z *= .55f; D = D.GetSafeNormal(); if (bLookBack) D = -Fw; CamDir = FMath::VInterpTo(CamDir, D, Dt, bLookBack ? 30 : 5.2f).GetSafeNormal();
		const float Dist = (Hi ? 900 : 560) + Sp * 1.7f - LonG * 3.5f, Ht = Hi ? 480 : 196; FVector Want = Lc - CamDir * Dist + FVector(0, 0, Ht); const float Az = CamP.Z + (Want.Z - CamP.Z) * (1 - FMath::Exp(-Dt * 9)); CamP = FVector(Want.X, Want.Y, FMath::Abs(Az - Want.Z) > 200 ? Want.Z : Az); CamP.Z = FMath::Max(CamP.Z, FRallyStage::Get().Height(CamP.X * .01, CamP.Y * .01) * 100 + 60);
		P = CamP + Sh * (Buzz * 1.3f + Shake * 16); AimZ = Swing(AimZ, float(Lc.Z), AimV, .16f, Dt); if (FMath::Abs(AimZ - Lc.Z) > 120) { AimZ = Lc.Z; AimV = 0; }      // the view rides over bumps instead of nodding at each one
		const FVector Ahead = FVector(Lc.X, Lc.Y, AimZ) + CamDir * (Hi ? 260 : 210) + FVector(0, 0, Hi ? 60 : 92); R = (Ahead - P).Rotation(); R.Roll = Sh.Y * Shake * 1.6f; OrbitView(P, R, Lc, Ahead, Dt); F = (Hi ? 60 : 66) + FMath::Min(Sp * .42f, 17.f);
	}
	FilmView(P, R, F, Dt);
	Fov = FMath::FInterpTo(Fov, F, Dt, Cam >= ERallyCam::Menu ? 100 : 5); Camera->SetWorldLocationAndRotation(P, R); Camera->SetFieldOfView(Fov);
	if (bTrace) { const FRotator Cr = X.Rotator(); Trace += FString::Printf(TEXT("%.6f,%.6f,%.3f,%.3f,%.3f,%.4f,%.4f,%.4f,%.3f,%.3f,%.3f,%.4f,%.4f,%.4f,%.4f,%.4f\n"), GetWorld()->GetTimeSeconds(), Dt, Lc.X, Lc.Y, Lc.Z, Cr.Pitch, Cr.Yaw, Cr.Roll, P.X, P.Y, P.Z, R.Pitch, R.Yaw, R.Roll, LonG, Sp); }
	 Camera->PostProcessSettings.bOverride_AutoExposureBias = Cam == ERallyCam::Menu && !bTv; Camera->PostProcessSettings.AutoExposureBias = -1.15f; Camera->PostProcessSettings.bOverride_VignetteIntensity = true; Camera->PostProcessSettings.VignetteIntensity = .4f + FMath::Min(Sp / 160, .25f);
}
