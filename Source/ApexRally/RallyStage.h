#pragma once
#include "CoreMinimal.h"

struct FStagePoint { FVector P; float Width, Bank, Curv; };            // metres, curvature > 0 bends right
struct FPaceNote { float Start, End; int32 Dir, Severity; float Radius; FString Mod; bool bCrest = false, bJump = false; };
struct FSurface { float Mu, Drag, Rough, Loose; bool bRoad; };

/** Stage data shared by physics, HUD, audio and FX. Read-only after Load, so any thread may query it. Units: metres. */
class APEXRALLY_API FRallyStage
{
public:
	static const FRallyStage& Get();
	double Height(double X, double Y) const;                              // same triangles as the rendered landscape
	double RoughHeight(double X, double Y, const FSurface& S) const;      // plus small bumps only the suspension feels
	FVector Normal(double X, double Y) const;
	/** Nearest centreline sample. Hint < 0 searches everywhere, otherwise a window around it. */
	int32 Nearest(double X, double Y, int32 Hint) const;
	/** Signed lateral offset (right positive) and stage distance (0 at the start line). */
	void Locate(double X, double Y, int32 Idx, float& Lateral, float& Dist) const;
	FSurface Surface(float AbsLateral, float HalfWidth, float Dist) const;
	FVector PointAt(float Dist) const;
	FVector TangentAt(float Dist) const;
	const FStagePoint& SampleAt(float Dist) const { return Points[FMath::Clamp(FMath::RoundToInt(Dist + Lead), 0, Points.Num() - 1)]; }
	float MaxSpeedAt(float Dist, float Mu) const;

	TArray<FStagePoint> Points;
	TArray<FPaceNote> Notes;
	TArray<float> Splits;
	FString Name, Code;
	float Length = 1, Lead = 0;
	bool bValid = false;
private:
	void Load();
	TArray<uint16> H; int32 N = 0; double Cell = 1, Half = 0, ZMin = 0, ZMax = 1;
};
