#include "RallySim.h"
#include "RallyStage.h"

static constexpr float RPM2RAD = PI / 30.f;
float FRallySim::TorqueCurve(float R) const
{	// restricted 1.6 turbo: thin below 2500, flat and strong 3500-6000, tailing off to the limiter
	static const FVector2f K[] = { {0,.35f},{1500,.45f},{2500,.72f},{3500,.97f},{4500,1.f},{5500,.97f},{6500,.87f},{7600,.72f},{8200,.3f} };
	for (int32 i = 1; i < UE_ARRAY_COUNT(K); ++i) if (R < K[i].X) return FMath::Lerp(K[i - 1].Y, K[i].Y, (R - K[i - 1].X) / (K[i].X - K[i - 1].X)); return .1f;
}
bool FRallySim::Contact(const FRallyTune& T, int32 W, const FVector& X, const FQuat& R, int32 Idx, float& Len, FVector& Pt, FVector& N, FSurface& Sf)
{
	const FRallyStage& St = FRallyStage::Get(); const FVector Up = R.GetUpVector(), Top = X + R.RotateVector(HubLocal(T, W, 0));
	Len = T.Travel; if (Up.Z < .25f || !St.bValid) return false;
	float Lat, D; St.Locate(Top.X, Top.Y, FMath::Max(Idx, 0), Lat, D); Sf = St.Surface(FMath::Abs(Lat), St.SampleAt(D).Width * .5f, D);
	double L = T.Travel + T.Radius;                                                  // march along the strut to the ground
	for (int32 i = 0; i < 4; ++i) { const FVector P = Top - Up * L; L += (P.Z - St.RoughHeight(P.X, P.Y, Sf)) / Up.Z * .92; }
	Pt = Top - Up * L; N = St.Normal(Pt.X, Pt.Y); const double Hub = L - T.Radius; if (Hub >= T.Travel) return false;
	Len = FMath::Max(Hub, -.10); return true;
}
void FRallySim::Step(float Dt, const FVector& X, const FQuat& R, const FVector& V, const FVector& Om, const FRallyInput& In, const FRallyHealth& Hp, FVector& Force, FVector& Torque)
{
	const FRallyStage& St = FRallyStage::Get(); Force = Torque = FVector::ZeroVector; if (!St.bValid) return;
	const FVector Fw = R.GetForwardVector(), Rt = R.GetRightVector(), Up = R.GetUpVector(); const float Speed = V.Size(), Vx = V | Fw, Vy = V | Rt, YawR = Om | Up;
	S.TrackIdx = St.Nearest(X.X, X.Y, S.TrackIdx); St.Locate(X.X, X.Y, S.TrackIdx, S.Lateral, S.Dist); S.SpeedFwd = Vx;
	S.SlipAngle = Speed > 2.5f ? FMath::Atan2(Vy, FMath::Abs(Vx)) : 0.f;

	// ---- steering: input asks for tyre slip around the direction the front axle is really travelling, so slides are held, not fought
	const float VyF = Vy + YawR * T.AxF, BetaF = Speed > 3 ? FMath::Atan2(VyF, FMath::Max(FMath::Abs(Vx), 3.f)) : 0.f, Fast = FMath::Clamp((Speed - 4) / 22.f, 0.f, 1.f);
	const float Range = FMath::Lerp(T.MaxSteer, T.PeakAngle * 1.12f, FMath::Pow(Fast, .6f)), Align = (In.bAssist ? T.AssistAlign : .35f) * FMath::Clamp((Vx - 3) / 6.f, 0.f, 1.f);
	const float Want = FMath::Clamp(In.Steer * Range + Align * FMath::Clamp(BetaF, -.6f, .6f), -T.MaxSteer, T.MaxSteer); S.Steer += FMath::Clamp(Want - S.Steer, -5.5f * Dt, 5.5f * Dt);
	const float Lame = 1 - Hp.Steering; const float SteerNow = S.Steer * (1 - .3f * Lame) + Lame * .035f * FMath::Sin(S.Dist * .9f);

	// ---- suspension
	struct FC { bool b = false; float Len = 0, Fz = 0; FVector P, N, Fd, Rd, Fsum = FVector::ZeroVector; float Vl = 0, Vs = 0; FSurface Sf; } C[4]; int32 Ground = 0; float Comp[4];
	for (int32 i = 0; i < 4; ++i) { C[i].b = Contact(T, i, X, R, S.TrackIdx, C[i].Len, C[i].P, C[i].N, C[i].Sf); Comp[i] = T.Travel - C[i].Len; }
	for (int32 i = 0; i < 4; ++i)
	{
		FWheelState& W = S.W[i]; const bool F = i < 2; const float K = (F ? T.SpringF : T.SpringR) * FMath::Lerp(.45f, 1.f, Hp.Susp[i]); if (PrevLen[i] < 0) PrevLen[i] = C[i].Len;
		const float Rate = FMath::Clamp((PrevLen[i] - C[i].Len) / Dt, -6.f, 6.f); PrevLen[i] = C[i].Len; W.bGround = C[i].b; W.Comp = Comp[i] / T.Travel; W.Load = 0; W.Slide = 0; if (!C[i].b) continue;
		++Ground; const float Stop = FMath::Max(0.f, Comp[i] - T.Travel * .82f);
		float Fz = K * Comp[i] + 260000.f * Stop + (Rate > 0 ? T.Bump * FMath::Min(Rate, 1.f) + T.Bump * .45f * FMath::Max(Rate - 1.f, 0.f) : T.Rebound * Rate) * FMath::Lerp(.4f, 1.f, Hp.Susp[i]) + (F ? T.ArbF : T.ArbR) * (Comp[i] - Comp[i ^ 1]);
		Fz = FMath::Clamp(Fz, 0.f, 26000.f); C[i].Fz = W.Load = Fz; W.Loose = C[i].Sf.Loose; W.bRoad = C[i].Sf.bRoad; W.Contact = C[i].P;
		W.Steer = (F ? SteerNow * ((i & 1) == (SteerNow > 0) ? 1.05f : .95f) : 0.f) + Hp.Toe[i];
		const FVector D = R.RotateVector(FVector(FMath::Cos(W.Steer), FMath::Sin(W.Steer), 0)); C[i].Fd = (D - C[i].N * (D | C[i].N)).GetSafeNormal(); C[i].Rd = C[i].N ^ C[i].Fd;
		const FVector Vp = V + (Om ^ (C[i].P - X)); C[i].Vl = Vp | C[i].Fd; C[i].Vs = Vp | C[i].Rd;
	}
	S.AirTime = Ground ? 0 : S.AirTime + Dt; if (!Ground) S.LastAir = S.AirTime;

	// ---- gearbox
	float Wavg = 0; for (auto& W : S.W) Wavg += W.Omega * .25f;
	const bool bRev = In.bAuto && In.Brake > .1f && In.Throttle < .1f && Vx < 1.2f && !In.bHold; float Thr = In.Throttle, Brk = In.Brake;
	if (In.bAuto && S.Gear == 0) { if (In.Throttle > .1f && Vx > -1.5f) S.Gear = 1; else { Thr = In.Brake; Brk = In.Throttle; } } else if (bRev) { S.Gear = 0; Thr = In.Brake; Brk = 0; }
	if (S.ShiftT > 0) S.ShiftT -= Dt;
	else if (S.Gear > 0 || !In.bAuto)
	{
		int32 G = S.Gear; const float R0 = FMath::Abs(FMath::Max(Vx, 0.f) / T.Radius * T.Gears[S.Gear]) / RPM2RAD;
		if (In.bAuto) { if (R0 > FMath::Lerp(5600.f, T.Redline - 350, Thr) && G < 5 && Ground > 1) ++G; else if (G > 1 && R0 * T.Gears[G - 1] / T.Gears[G] < FMath::Lerp(3900.f, 5900.f, FMath::Max(Thr, Brk))) --G; }
		else if (In.Shift) G = FMath::Clamp(G + In.Shift, 0, 5);
		if (G != S.Gear) { S.Gear = G; S.ShiftT = T.ShiftTime * (1 + 3.5f * (1 - Hp.Gearbox)); }
	}
	const float Ratio = T.Gears[S.Gear], WheelRpm = FMath::Abs(Wavg * Ratio) / RPM2RAD, Launch = FMath::Lerp(T.Idle, 4300.f, Thr);
	const float Target = In.bHold ? FMath::Lerp(T.Idle, 5600.f, Thr) + 350 * FMath::Sin(S.Dist + GFrameCounter * .5f) * Thr : FMath::Max(WheelRpm, S.Gear <= 1 ? Launch : T.Idle); S.Rpm += (Target - S.Rpm) * FMath::Min(1.f, Dt * (In.bHold ? 7 : 24));
	const float Overheat = FMath::Lerp(.55f, 1.f, Hp.Cooling); const bool Cut = S.ShiftT > 0 || WheelRpm > T.Redline;
	S.Boost += ((Thr > .1f ? FMath::Clamp((S.Rpm - 1800) / 1800.f, .25f, 1.f) * Thr : .3f) * Hp.Turbo - S.Boost) * Dt * (Thr > .1f ? 5.f : 2.f);
	float Eng = Cut || In.bHold ? 0 : Thr * T.PeakTorque * TorqueCurve(S.Rpm) * (.55f + .45f * S.Boost) * FMath::Lerp(.35f, 1.f, Hp.Engine) * Overheat; S.Load = Cut ? 0 : Thr;
	float Drive = Eng * Ratio * .88f; if (Thr < .05f && !Cut && WheelRpm > T.Idle) Drive -= FMath::Sign(Wavg) * FMath::Abs(Ratio) * 38.f;    // engine braking

	// ---- tyres and driveline, sub-stepped because wheels are light
	const int32 Sub = 4; const float H = Dt / Sub; const bool HB = In.Hand > .1f; S.AbsActive = 0;
	for (int32 k = 0; k < Sub; ++k)
	{
		const float AF = (S.W[0].Omega + S.W[1].Omega) * .5f, AR = (S.W[2].Omega + S.W[3].Omega) * .5f, Lock = HB ? 0.f : FMath::Clamp((AF - AR) * 60.f, -900.f, 900.f);
		for (int32 i = 0; i < 4; ++i)
		{
			FWheelState& W = S.W[i]; const bool F = i < 2; float Tq = HB ? (F ? Drive * .5f : 0) : Drive * (F ? .235f : .265f); Tq += (F ? -Lock : Lock) * .5f + FMath::Clamp((S.W[i ^ 1].Omega - W.Omega) * (F ? 14.f : 26.f), -500.f, 500.f);
			float Fx = 0, Fy = 0, Slope = 0; const float Rr = T.Radius * FMath::Lerp(.86f, 1.f, Hp.Tyre[i]);
			if (C[i].b && C[i].Fz > 1)
			{
				const float Den = FMath::Max(FMath::Abs(C[i].Vl), 2.5f), Sx = (W.Omega * Rr - C[i].Vl) / Den / T.PeakSlip, Sy = -C[i].Vs / Den / T.PeakAngle, Rho = FMath::Sqrt(Sx * Sx + Sy * Sy) + 1e-5f;
				const float B = FMath::Tan(PI / (2 * T.ShapeC)), Fz = C[i].Fz, Mu = C[i].Sf.Mu * (1.05f - .05f * Fz / 3300.f) * FMath::Lerp(.52f, 1.f, Hp.Tyre[i]) * (F ? 1.02f : 1.f), M = Mu * Fz * FMath::Sin(T.ShapeC * FMath::Atan(B * Rho));
				Fx = M * Sx / Rho; Fy = M * Sy / Rho; Slope = M / Rho / T.PeakSlip * Rr / Den; W.SlipX = Sx; W.SlipY = Sy; W.Slide = FMath::Max(W.Slide, FMath::Clamp(Rho - .7f, 0.f, 3.f) * FMath::Min(1.f, FMath::Max(FMath::Abs(C[i].Vs), FMath::Abs(W.Omega * Rr - C[i].Vl)) / 3.f));
			}
			float Br = Brk * (F ? T.BrakeF : T.BrakeR) * FMath::Lerp(.3f, 1.f, Hp.Brakes) + (HB && !F ? T.HandBrake * In.Hand : 0) + (In.bHold ? 4000 : 0);
			if (In.bAssist && !HB && Brk > 0 && W.SlipX < -1.5f && C[i].Vl > 4) { Br *= .30f; S.AbsActive = 1; }                                                   // gravel ABS: lets the wheel dig in, not lock
			Br += C[i].Sf.Drag * C[i].Fz * Rr * (C[i].b ? 1 : 0);
			W.Omega += H * (Tq - Fx * Rr) / (T.WheelI + H * Rr * Slope); const float Stop = Br * H / T.WheelI; W.Omega = FMath::Abs(W.Omega) <= Stop ? 0 : W.Omega - FMath::Sign(W.Omega) * Stop; W.Omega = FMath::Clamp(W.Omega, -90.f, 230.f);
			C[i].Fsum += (C[i].Fd * Fx + C[i].Rd * Fy) / Sub;
		}
	}
	for (auto& c : C) if (c.b)
	{
		const FVector Fc = c.Fsum + c.N * c.Fz; Force += Fc; const FVector Arm = c.P - X;
		Torque += Arm ^ (c.N * c.Fz); const FVector Lifted = Arm + Up * T.CGz * .42f; Torque += Lifted ^ c.Fsum;                                               // roll centres: keeps the lean but not the rollovers
	}
	// ---- aero, resistance, assists
	Force -= V * Speed * T.DragA; if (Ground) Force -= Up * T.Down * Vx * Vx; 
	if (Ground >= 2)
	{
		Force -= V.GetSafeNormal() * FMath::Min(Speed, 1.f) * 90;
		if (In.bAssist)
		{	// the wheel asks for a rate of turn; yaw is nudged towards it and wide slides are gathered up. Loose on the handbrake.
			const float Go = FMath::Clamp((Vx - 3) / 6, 0.f, 1.f), RMax = FMath::Min(1.9f, T.AssistTurn * 9.81f / FMath::Max(Vx, 3.f)), Ex = S.SlipAngle - FMath::Clamp(S.SlipAngle, -T.AssistSlide, T.AssistSlide);
			const float Des = In.Steer * RMax * Hp.Steering + 1.6f * FMath::Clamp(Ex, -.7f, .7f), Err = FMath::Clamp((Des - YawR) * T.AssistYaw, -T.AssistMax, T.AssistMax); Torque += Up * Err * T.Izz * Go * (HB ? .12f : 1.f) * (Ground / 4.f);
		}
		const FVector Side(Rt.X, Rt.Y, 0); const float Lean = FMath::Asin(FMath::Clamp(Rt.Z - (C[0].b ? -(C[0].N | Side) : 0.f), -1.f, 1.f)), Over = Lean - FMath::Clamp(Lean, -.14f, .14f), RollR = Om | Fw;      // a hand under the low side before it tips
		if (In.bAssist && FMath::Abs(Over) > 0 && FMath::Abs(Over) < .8f) Torque += Fw * T.Ixx * (-Over * 55.f - RollR * 6.f);
	}
	else if (!Ground) { const FVector L = R.UnrotateVector(Om); Torque -= R.RotateVector(FVector(L.X * T.Ixx * 1.6f, L.Y * T.Iyy * 1.3f, L.Z * T.Izz * .5f)); }
	if ((In.bHold || (Brk > .5f && Speed < .6f)) && Ground) { Force -= (V - Up * (V | Up)) * T.Mass * 14.f + FVector(0, 0, 0); FVector Gt = FVector(0, 0, -9.81f * T.Mass); Gt -= C[0].N * (Gt | C[0].N); Force -= Gt; Torque -= Up * YawR * T.Izz * 10; }
}
