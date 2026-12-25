#include "RallyAudio.h"

URallyAudio::URallyAudio(const FObjectInitializer& OI) : Super(OI) { NumChannels = 2; bAutoActivate = true; }
bool URallyAudio::Init(int32& SampleRate)
{
	Sr = SampleRate; NumChannels = 2; const float F[4] = { 92, 215, 470, 1150 }, Q[4] = { 2.2f, 3.f, 3.5f, 3.f }; for (int i = 0; i < 4; ++i) Ex[i].Set(F[i], Q[i], Sr);
	Met[0].Set(330, 14, Sr); Met[1].Set(870, 18, Sr); Met[2].Set(1930, 16, Sr); Grav[0].Set(780, 1.2f, Sr); Grav[1].Set(2600, 1.6f, Sr); return true;
}
int32 URallyAudio::OnGenerateAudio(float* Out, int32 Num)
{
	const float TR = Rpm, TL = Load, TB = Boost, TS = Slide, TV = Speed, TG = Ground, TM = Master, TI = Inside, TD = Damage, TLo = Loose, TF = Flat, K = 1 - FMath::Exp(-1.f / (Sr * .018f));
	const float Im = Impact.exchange(0.f); if (Im > 0) Hit = FMath::Max(Hit, FMath::Min(Im, 1.6f)); const int32 Sh = Shift; if (Sh != LastShift) { LastShift = Sh; Pop = 1.f; }
	static const float CylGain[4] = { 1.f, .82f, .94f, .74f };
	for (int32 n = 0; n + 1 < Num; n += 2)
	{
		R_ += (TR - R_) * K; L_ += (TL - L_) * K; B_ += (TB - B_) * K * .25f; S_ += (TS - S_) * K * .5f; V_ += (TV - V_) * K; G_ += (TG - G_) * K; M_ += (TM - M_) * K * .2f; In_ += (TI - In_) * K; D_ += (TD - D_) * K;
		const float N = Rnd(), Rn = R_ / 7600.f;
		// exhaust: four uneven pulses per two revolutions, rung through pipe resonances
		Ph += R_ / 60.f * 2.f / Sr; if (Ph >= 1) { Ph -= 1; Cyl = (Cyl + 1) & 3; if (L_ < .12f && R_ > 3300 && Rnd() > .72f) Pop = FMath::Max(Pop, .5f + .5f * FMath::Abs(Rnd())); if (D_ > .35f && Rnd() < D_ * .5f - .45f) Pulse = 0; else Pulse = CylGain[Cyl] * (.86f + .14f * Rnd()); }
		const float E = Pulse * FMath::Exp(-Ph * FMath::Lerp(9.f, 5.f, L_)) * FMath::Sin(PI * FMath::Min(1.f, Ph * 7.f)), Raw = (E - .22f) * (.35f + .65f * L_) + E * N * (.10f + .28f * L_);
		float X = Ex[0].Run(Raw) * 5.2f * (1 - .4f * Rn) + Ex[1].Run(Raw) * 5.f + Ex[2].Run(Raw) * 5.2f * (.5f + Rn) + Ex[3].Run(Raw) * 4.6f * Rn * (.4f + L_) + Raw * .32f;
		Pop *= .9988f; if (Pop > .01f) X += Ex[1].Run(N * Pop) * 1.1f + N * Pop * Pop * .55f;
		X = FMath::Tanh(X * (1.5f + 1.2f * L_)) * (.40f + .30f * L_ + .16f * Rn);
		// gears and turbo
		Gear += V_ * 13.2f / Sr; Gear -= FMath::FloorToFloat(Gear); const float Whine = (FMath::Sin(2 * PI * Gear) + .4f * FMath::Sin(4 * PI * Gear)) * FMath::Min(V_ / 45.f, 1.f) * (.018f + .05f * L_) * (.5f + 1.2f * In_);
		Turb += (3200 + 7800 * B_) / Sr; Turb -= FMath::FloorToFloat(Turb); if (PrevL > .5f && TL < .2f && B_ > .5f) { Bov = B_; PrevL = 0; } PrevL = FMath::Max(PrevL * .9999f, TL > .5f ? 1.f : 0.f); Bov *= .99982f;
		const float Turbo = FMath::Sin(2 * PI * Turb) * B_ * B_ * .022f + N * Bov * Bov * .07f * (.6f + .4f * FMath::Sin(Bov * 420));
		// gravel under the arches: rumble + spray + single stones
		LpG += (N - LpG) * .045f; LpG2 += (LpG - LpG2) * .05f; const float Sp = FMath::Min(V_ / 32.f, 1.3f); if (Rnd() > 1 - .0011f * Sp * (1 + 2 * S_)) Tick = .35f + .65f * FMath::Abs(Rnd()); Tick *= .9955f;
		const float Gr = G_ * (LpG2 * 7.5f * Sp + Grav[0].Run(N) * (.55f * Sp + 1.5f * S_) * TLo + Grav[1].Run(N) * (.12f * Sp + .75f * S_) * TLo + N * Tick * Tick * .28f);
		LpW += (N - LpW) * (.02f + .05f * Sp); const float Wind = LpW * V_ * V_ * .00034f; FlatPh += V_ / 2.04f / Sr; FlatPh -= FMath::FloorToFloat(FlatPh); const float Fl = TF * G_ * FMath::Exp(-FlatPh * 14) * LpG * 5 * FMath::Min(1.f, V_ / 6);
		// impacts: thump + sheet metal + debris
		Hit *= .99985f; float Hs = 0; if (Hit > .005f) { HitLp += (N - HitLp) * .02f; const float H2 = Hit * Hit; Hs = HitLp * 9 * H2 + (Met[0].Run(N * H2) * 5 + Met[1].Run(N * H2) * 4 + Met[2].Run(N * H2) * 3) + N * H2 * H2 * .25f; if (Hit < .35f) Hit *= .9997f; }
		float Y = X * FMath::Lerp(1.f, .72f, In_) + Whine + Turbo + Gr * FMath::Lerp(.62f, .85f, In_) + Wind + Fl + Hs * .8f; LpI += (Y - LpI) * .16f; Y = FMath::Lerp(Y, LpI * 1.35f, In_ * .7f);
		Dc = Y - DcX + .9985f * Dc; DcX = Y; const float O = FMath::Tanh(Dc * .85f) * M_ * .62f; const float W = Rnd() * Gr * .10f * M_; Out[n] = O + W; Out[n + 1] = O - W;
	}
	return Num;
}
