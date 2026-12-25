#pragma once
#include "GameFramework/Pawn.h"
#include "RallySim.h"
#include "RallyDriver.h"
#include "ProceduralMeshComponent.h"
#include "RallyCar.generated.h"
class UProceduralMeshComponent; class UStaticMeshComponent; class UMaterialInstanceDynamic; class UCameraComponent; class URallyAudio; class ARallyFX; class USceneCaptureComponent2D; class USpotLightComponent;

enum class ERallyCam : uint8 { Chase, High, Cockpit, Bonnet, Num, Menu, Orbit };
struct FCarPanel
{
	FName Name; TObjectPtr<UProceduralMeshComponent> Mesh; float Toughness = 0;               // m/s of hits before it comes off, 0 = never
	struct FSec { TArray<FVector> V, N, V0; TArray<int32> I, Weld; TArray<FVector2D> UV; TArray<FColor> C; TArray<struct FProcMeshTangent> T; int32 Welds = 0; }; TArray<FSec> S;
	FVector Center = FVector::ZeroVector, Hinge = FVector::ZeroVector; float Hurt = 0; bool bOff = false; FVector Vel, Spin; bool bRest = false; float OffT = 0;
};
struct FCrash { float Dv = 0; FVector Local = FVector::ZeroVector; double Time = -10; };

UCLASS() class APEXRALLY_API ARallyCar : public APawn
{
	GENERATED_BODY()
public:
	ARallyCar();
	virtual void FellOutOfWorld(const class UDamageType&) override {}
	virtual void OutsideWorldBounds() override {}
	virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void AsyncPhysicsTickActor(float Dt, float SimTime) override;
	void PlaceAt(float Dist, float Lateral = 0, float Yaw = -999); void Repair(); void SetInput(const FRallyInput& In); void ApplyHit(float Dv, const FVector& WorldP, const FVector& WorldN);
	FRallyState State() const; FVector VelocityMS() const; float SpeedKmh() const { return VelocityMS().Size() * 3.6f; }
	float StageTime = 0;
	/** mouse or right stick, degrees (up = look up) and zoom notches; the view glides back by itself once the car moves */
	void Look(float Yaw, float Pitch, float Notches, bool bStick, float Dt); void LookReset() { LookYaw = LookPitch = LookRet = 0; LookTo = LookVel = FVector2D::ZeroVector; LookIdle = 99; bLooking = false; Nudge = FVector2D::ZeroVector; }
	float FrameAvg = .02f, FrameDev = .003f, AimZ = 0, AimV = 0; void SmoothPhysics(float Dt);
	/** film cameras for trailers. Rig: circles or rides on the car (degrees from the nose, cm out, cm up). Drone: flies along the road (metres ahead, metres right, metres up) */
	struct FFilm { int32 Kind = 0; FVector A, B, Look; float Fov0 = 40, Fov1 = 40, T = 0, Dur = 1, Dist = -1, Stop = 4; FQuat Q = FQuat::Identity; FVector Pt = FVector::ZeroVector; bool bNew = true; } Film;
	bool FilmView(FVector& P, FRotator& R, float& F, float Dt);
	FString Trace; bool bTrace = false;                           // per-frame record of car and camera, for judging smoothness
	float LookYaw = 0, LookPitch = 0, Zoom = 1, ZoomTo = 1;      // where the view is now; the mouse moves LookTo and the view swings after it
	UPROPERTY(EditAnywhere) float LookLag = .24f;                 // seconds the view trails the mouse: more is heavier, 0.05 is nearly rigid
	void SetCam(ERallyCam C, bool bCut = true); ERallyCam GetCam() const { return Cam; }
	const FRallySim* Simulation() const { return &Sim; } float Audio01() const { return FMath::Min(1.f, Shake * .8f + Snap.W[2].Slide * .12f + (Snap.W[0].bRoad ? 0.f : .25f)); }
	FRallyHealth Health; float Structure = 1; bool bRetired = false; FCrash Crash; float DirtLevel = .35f;
	FTransform MenuCam; bool bTv = false; float TvFov = 40; /* trackside camera that follows the car */ float OrbitT = 0, Vol = 1; bool bAudioOn = true, bLookBack = false;
	UPROPERTY() TObjectPtr<ARallyFX> FX; UPROPERTY() TObjectPtr<UStaticMeshComponent> Hull;
private:
	UFUNCTION() void OnHit(UPrimitiveComponent* C, AActor* O, UPrimitiveComponent* OC, FVector Imp, const FHitResult& H);
	void BuildPanel(const TCHAR* Name, float Tough); void Dent(FCarPanel& P, const FVector& L, const FVector& D, float Depth, float Rad); void Detach(FCarPanel& P, const FVector& Kick); void Upload(FCarPanel& P);
	void UpdateVisuals(float Dt); void UpdateFX(float Dt); void UpdateCamera(float Dt); void UpdateAudio();
	UPROPERTY() TArray<TObjectPtr<UProceduralMeshComponent>> Procs; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Wheels; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Brakes; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Inside;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Chassis; UPROPERTY() TObjectPtr<UStaticMeshComponent> Lamps; UPROPERTY() TObjectPtr<UStaticMeshComponent> Steering; UPROPERTY() TObjectPtr<USceneComponent> Body; UPROPERTY() TObjectPtr<UCameraComponent> Camera;
	UPROPERTY() TObjectPtr<URallyAudio> Audio; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Paint; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> TailMat; UPROPERTY() TObjectPtr<class UTextureRenderTarget2D> DashRT; UPROPERTY() TObjectPtr<class UPointLightComponent> CabinFill;
	UPROPERTY() TObjectPtr<USceneCaptureComponent2D> Mirror; UPROPERTY() TArray<TObjectPtr<USpotLightComponent>> Heads;
	TArray<FCarPanel> Panels; TArray<TArray<FCarPanel::FSec>> Fresh;
	FRallySim Sim; mutable FCriticalSection Lock; FRallyInput Input; FRallyState Snap; FRallyHealth SnapHp; FVector SnapV = FVector::ZeroVector, SnapOm = FVector::ZeroVector; int32 PendingShift = 0; bool bResetSim = false; FVector ResetAt = FVector::ZeroVector; int32 ResetWait = 0;
	float LookIdle = 99, LookRet = 0, LookClear = 1; float ZoomVel = 0; FVector2D LookTo = FVector2D::ZeroVector, LookVel = FVector2D::ZeroVector; bool bLooking = false; FVector2D Nudge = FVector2D::ZeroVector; void LookUpdate(float Dt, float Speed); void OrbitView(FVector& P, FRotator& R, const FVector& Car, const FVector& Ahead, float Dt);
	ERallyCam Cam = ERallyCam::Chase; FVector CamP = FVector::ZeroVector, CamDir = FVector::ForwardVector, ShakeV = FVector::ZeroVector; float Fov = 70, Shake = 0, SpinA[4] = { 0,0,0,0 }, Emit[4] = { 0,0,0,0 }, StoneT = 0, LastGear = 1, PrevAir = 0, SteamT = 0, HeadBob = 0, LatG = 0, LonG = 0, CockpitFov = 78; FVector PrevV = FVector::ZeroVector; int32 MirrorTick = 0;
	bool bPlaced = false; std::atomic<bool> bBody{ false }; void PrepBody();
};
