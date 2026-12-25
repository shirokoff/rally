#pragma once
#include "RallySim.h"
#include "RallyStage.h"

/** Pace-note following autopilot: menu/attract driving, benchmark times and automated tests. */
struct FRallyDriver
{
	float Pace = .9f, SteerF = 0;
	FRallyInput Drive(const FRallySim& Sim, const FVector& X, const FQuat& R, const FVector& V, float Dt)
	{
		const FRallyStage& St = FRallyStage::Get(); const FRallyState& S = Sim.S; FRallyInput In; const float Sp = V.Size();
		float Vt = 60; for (float D = 0; D < 150; D += 3) {
			const float Q = S.Dist + D + 2, Kv = float(St.PointAt(Q + 5).Z - 2 * St.PointAt(Q).Z + St.PointAt(Q - 5).Z) / 25.f;          // crests: do not fly into the next corner
			const float Mu = .82f * Pace, Lift = FMath::Max(-Kv, 0.f), Vc = FMath::Min(FMath::Sqrt(Mu * 9.81f / FMath::Max(FMath::Abs(St.SampleAt(Q).Curv) + Mu * Lift, .0009f)), Lift > .002f ? FMath::Sqrt(12.f * Pace / Lift) : 60.f); Vt = FMath::Min(Vt, FMath::Sqrt(Vc * Vc + 2 * 5.6f * Pace * D));
		}
		const float Look = 5.f + Sp * .42f; FVector P = St.PointAt(S.Dist + Look); const FVector L = R.UnrotateVector(P - X); const float Ang = FMath::Atan2(L.Y, L.X);
		const float Fast = FMath::Clamp((Sp - 4) / 22.f, 0.f, 1.f), Range = FMath::Lerp(Sim.T.MaxSteer, Sim.T.PeakAngle * 1.12f, FMath::Pow(Fast, .6f));
		SteerF += ((Ang * 1.7f - .10f * (V | R.GetRightVector()) / FMath::Max(Sp, 4.f)) / Range - SteerF) * FMath::Min(1.f, Dt * 14); In.Steer = FMath::Clamp(SteerF, -1.f, 1.f);
		const float Slip = FMath::Abs(S.SlipAngle), E = Vt - Sp; In.Throttle = FMath::Clamp(E * .45f + .25f, 0.f, 1.f) * FMath::Clamp(1.35f - Slip * 1.6f, .3f, 1.f); In.Brake = FMath::Clamp(-E * .28f - .1f, 0.f, 1.f);
		if (St.SampleAt(S.Dist + 4).Curv && 1.f / FMath::Max(1e-3f, FMath::Abs(St.SampleAt(S.Dist + 6).Curv)) < 19 && Sp > 10 && Slip < .35f) In.Hand = .8f;
		return In;
	}
};

/** Turns on/off keys into a hand on the wheel. Shared by the game and the offline tests. */
struct FRallyKeys
{
	float Steer = 0, Thr = 0, Brk = 0;
	float InSlow = 4.6f, InFast = 2.4f, OutSlow = 5.f, OutFast = 3.2f;
	void Update(float KS, float KT, float KB, float Speed, float Dt)
	{
		const float F = FMath::Clamp(Speed / 34, 0.f, 1.f), In = FMath::Lerp(InSlow, InFast, F), Out = FMath::Lerp(OutSlow, OutFast, F);
		// the first part of the travel is quick, the last part takes a held key: taps give small corrections, holding gives full lock
		const float Rate = KS == 0 ? Out * (.45f + .55f * FMath::Abs(Steer)) : KS * Steer < 0 ? In + Out : In * FMath::Lerp(1.15f, .55f, FMath::Abs(Steer));
		Steer = FMath::FInterpConstantTo(Steer, KS, Dt, Rate); Thr = FMath::FInterpConstantTo(Thr, KT, Dt, KT > Thr ? 6.5f : 10); Brk = FMath::FInterpConstantTo(Brk, KB, Dt, KB > Brk ? 4.5f : 12);
	}
};
/** A test player that can only hold or release W A S D, deciding about as often as a person does. */
struct FRallyKeyBot
{
	FRallyDriver D; float T = 0; int32 KS = 0; bool KT = false, KB = false, KH = false;
	void Update(const FRallySim& Sim, const FVector& X, const FQuat& R, const FVector& V, float HeldSteer, float Dt)
	{
		const FRallyInput A = D.Drive(Sim, X, R, V, Dt); T -= Dt; if (T > 0) return; T = .08f; const float E = A.Steer - HeldSteer;
		KS = E > .16f ? 1 : E < -.16f ? -1 : (FMath::Abs(A.Steer) > .22f && A.Steer * HeldSteer > 0 && E * A.Steer > -.03f) ? int32(FMath::Sign(A.Steer)) : 0; KB = A.Brake > .3f; KT = !KB && A.Throttle > .42f; KH = A.Hand > .5f;
	}
};
