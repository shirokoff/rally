#include "RallySimTestCommandlet.h"
#include "RallyDriver.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace { struct FBody { FVector X, V = FVector::ZeroVector, Om = FVector::ZeroVector; FQuat R;
	void Step(FRallySim& S, const FRallyInput& In, const FRallyHealth& H, float Dt) { FVector F, T; S.Step(Dt, X, R, V, Om, In, H, F, T); V += (F / S.T.Mass + FVector(0, 0, -9.81)) * Dt; const FVector L = R.UnrotateVector(T); Om += R.RotateVector(FVector(L.X / S.T.Ixx, L.Y / S.T.Iyy, L.Z / S.T.Izz)) * Dt; Om *= 1 - .02f * Dt; X += V * Dt; if (!Om.IsNearlyZero()) R = (FQuat(Om.GetSafeNormal(), Om.Size() * Dt) * R).GetNormalized();
		const double G = FRallyStage::Get().Height(X.X, X.Y) + .22; if (X.Z < G) { X.Z = G; V.Z = FMath::Max(V.Z, 0.); V *= .995; } } };
	FBody At(float D) { const auto& St = FRallyStage::Get(); FBody B; B.X = St.PointAt(D) + FVector(0, 0, .52); B.R = FRotationMatrix::MakeFromXZ(St.TangentAt(D), FVector::UpVector).ToQuat(); return B; } }

int32 URallySimTestCommandlet::Main(const FString& Params)
{
	const FRallyStage& St = FRallyStage::Get(); if (!St.bValid) return 1; const float Dt = 1 / 120.f; FRallyHealth H;
	{	// rest: ride height and stability
		FRallySim S; FBody B = At(0); FRallyInput In; In.bHold = true; for (int i = 0; i < 480; ++i) B.Step(S, In, H, Dt);
		UE_LOG(LogTemp, Display, TEXT("REST cg above road %.3f (design %.3f) speed %.4f comp %.2f %.2f %.2f %.2f"), B.X.Z - St.Height(B.X.X, B.X.Y), S.T.CGz, B.V.Size(), S.S.W[0].Comp, S.S.W[1].Comp, S.S.W[2].Comp, S.S.W[3].Comp);
		In = {}; In.Throttle = 1; float T = 0, T60 = 0, T100 = 0; FRallyDriver Dr; while (T < 14 && !T100) { auto A = Dr.Drive(S, B.X, B.R, B.V, Dt); In.Steer = A.Steer; B.Step(S, In, H, Dt); T += Dt; if (!T60 && B.V.Size() > 16.67) T60 = T; if (B.V.Size() > 27.78) T100 = T; }
		const FVector P0 = B.X; const float V0 = B.V.Size(); In.Throttle = 0; In.Brake = 1; float Tb = 0; while (B.V.Size() > 1 && Tb < 9) { auto A = Dr.Drive(S, B.X, B.R, B.V, Dt); In.Steer = A.Steer; B.Step(S, In, H, Dt); Tb += Dt; }
		UE_LOG(LogTemp, Display, TEXT("ACCEL 0-60 %.2fs 0-100 %.2fs | BRAKE %.0f km/h->0 %.1fm %.2fs"), T60, T100, V0 * 3.6, FVector::Dist(P0, B.X), Tb);
	}
	TArray<float> Paces{ .8f, .9f, 1.f, 1.06f, 1.12f, -.7f, -.8f, -.9f, -.96f, -1.02f };                 // negative = keyboard only
	for (float PaceIn : Paces)
	{
		const float Pace = FMath::Abs(PaceIn); const bool bKeys = PaceIn < 0; FRallyKeys Ky; FRallyKeyBot Bot; Bot.D.Pace = Pace;
		FRallySim S; FBody B = At(0); FRallyDriver Dr; Dr.Pace = Pace; float T = 0, VMax = 0, Air = 0, MaxAir = 0, MaxSlip = 0, SlipT = 0, Off = 0, MaxLat = 0, MinUp = 1; int32 Spins = 0; bool Sp = false; float Stuck = 0; FString Sps, Bench; float NextB = 0; FRallyInput Last; float Trace = 0; FParse::Value(*Params, TEXT("trace="), Trace); int32 NextS = 0;
		while (S.S.Dist < St.Length && T < 600 && Stuck < 5)
		{
			if (bKeys) { Bot.Update(S, B.X, B.R, B.V, Ky.Steer, Dt); Ky.Update(Bot.KS, Bot.KT, Bot.KB, B.V.Size(), Dt); Last = FRallyInput(); Last.Steer = Ky.Steer; Last.Throttle = Ky.Thr; Last.Brake = Ky.Brk; Last.Hand = Bot.KH; } else Last = Dr.Drive(S, B.X, B.R, B.V, Dt); B.Step(S, Last, H, Dt); T += Dt; VMax = FMath::Max(VMax, (float)B.V.Size()); const float A = FMath::Abs(S.S.SlipAngle); if (B.V.Size() > 5) { MaxSlip = FMath::Max(MaxSlip, A); if (A > .2f) SlipT += Dt; } if (A > 1.6f && !Sp) { ++Spins; Sp = true; UE_LOG(LogTemp, Display, TEXT("   spin at %.0fm"), S.S.Dist); } if (A < .5f) Sp = false;
			if (Trace && bKeys && Pace == .8f && FMath::Fmod(T, .1f) < Dt && S.S.Dist > Trace && S.S.Dist < Trace + 130) UE_LOG(LogTemp, Display, TEXT("STAGE   t%.2f d%.0f v%.0f lat%.1f slip%.0f yaw%.2f steer%.2f in(%.2f %.2f %.2f h%.1f) R%.0f load %.0f %.0f %.0f %.0f roll%.0f air%.2f"), T, S.S.Dist, B.V.Size() * 3.6, S.S.Lateral, FMath::RadiansToDegrees(S.S.SlipAngle), B.Om.Z, S.S.Steer, Last.Steer, Last.Throttle, Last.Brake, Last.Hand, 1 / St.SampleAt(S.S.Dist).Curv, S.S.W[0].Load, S.S.W[1].Load, S.S.W[2].Load, S.S.W[3].Load, FMath::RadiansToDegrees(FMath::Asin(B.R.GetRightVector().Z)), S.S.AirTime);
			if (S.S.AirTime > .06f) Air += Dt; MaxAir = FMath::Max(MaxAir, S.S.AirTime); if (FMath::Abs(S.S.Lateral) > St.SampleAt(S.S.Dist).Width * .5f) Off += Dt; MaxLat = FMath::Max(MaxLat, FMath::Abs(S.S.Lateral)); MinUp = FMath::Min(MinUp, (float)B.R.GetUpVector().Z); Stuck = B.V.Size() < 1 ? Stuck + Dt : 0;
			while (S.S.Dist >= NextB && NextB <= St.Length) { Bench += FString::Printf(TEXT("%.3f\n"), T); NextB += 20; }
			if (NextS < St.Splits.Num() && S.S.Dist > St.Splits[NextS]) { Sps += FString::Printf(TEXT(" %.2f"), T); ++NextS; }
		}
		if (!bKeys && Pace == 1.f && S.S.Dist >= St.Length) { Bench += FString::Printf(TEXT("%.3f\n"), T); FFileHelper::SaveStringToFile(Bench, *(FPaths::ProjectContentDir() / TEXT("StageData/bench.txt"))); }
		UE_LOG(LogTemp, Display, TEXT("STAGE %s pace %.2f: %s %.2fs avg %.0f max %.0f km/h | air %.1fs longest %.2f | sliding %.1fs peak slip %.0fdeg spins %d | off-road %.1fs maxlat %.1f minUp %.2f splits%s"), bKeys ? TEXT("KEYS") : TEXT("auto"), Pace, S.S.Dist >= St.Length ? TEXT("FINISH") : *FString::Printf(TEXT("DNF@%.0f"), S.S.Dist), T, S.S.Dist / T * 3.6, VMax * 3.6, Air, MaxAir, SlipT, FMath::RadiansToDegrees(MaxSlip), Spins, Off, MaxLat, MinUp, *Sps);
	}
	return 0;
}
