#pragma once
#include "Components/SynthComponent.h"
#include <atomic>
#include "RallyAudio.generated.h"

/** Fully synthesised car: exhaust pulses, straight-cut gears, turbo, anti-lag, gravel, wind and impacts. */
UCLASS() class APEXRALLY_API URallyAudio : public USynthComponent
{
	GENERATED_BODY()
public:
	URallyAudio(const FObjectInitializer& OI);
	std::atomic<float> Rpm{ 1500 }, Load{ 0 }, Boost{ 0 }, Slide{ 0 }, Speed{ 0 }, Ground{ 1 }, Loose{ .6f }, Inside{ 0 }, Damage{ 0 }, Master{ 0 }, Flat{ 0 };
	std::atomic<float> Impact{ 0 }; std::atomic<int32> Shift{ 0 };
protected:
	virtual bool Init(int32& SampleRate) override;
	virtual int32 OnGenerateAudio(float* Out, int32 Num) override;
private:
	struct FRes { float Ca = 0, Cb = 0, Y1 = 0, Y2 = 0, G = 1; void Set(float F, float Q, float InSr) { const float R = FMath::Exp(-PI * F / Q / InSr); Ca = 2 * R * FMath::Cos(2 * PI * F / InSr); Cb = -R * R; G = 1 - R; } float Run(float X) { const float Y = X * G + Ca * Y1 + Cb * Y2; Y2 = Y1; Y1 = Y; return Y; } };
	float Sr = 48000, Ph = 0, Turb = 0, Gear = 0, R_ = 1500, L_ = 0, B_ = 0, S_ = 0, V_ = 0, G_ = 1, M_ = 0, In_ = 0, D_ = 0, Pulse = 0, Pop = 0, PopT = 0, Hit = 0, LpG = 0, LpG2 = 0, LpW = 0, LpI = 0, HitLp = 0, LpOut[2] = { 0,0 }, Tick = 0, Dc = 0, DcX = 0, FlatPh = 0, BovT = 0, Bov = 0, PrevL = 0; int32 Cyl = 0, LastShift = 0; uint32 Seed = 12345;
	FRes Ex[4], Met[3], Grav[2]; float Rnd() { Seed = Seed * 1664525u + 1013904223u; return float(Seed >> 8) / 8388608.f - 1.f; }
};
