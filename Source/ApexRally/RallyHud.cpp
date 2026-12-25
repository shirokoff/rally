#include "RallyHud.h"
#include "RallyGame.h"
#include "RallyStage.h"
#include "Rendering/DrawElements.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/Paths.h"
#include "Slate/WidgetRenderer.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Styling/CoreStyle.h"

namespace
{
	enum EF { Semi, Bold, Med, Ital }; using V2 = FVector2f; const FLinearColor Wh(1, 1, 1, 1), Red(.62f, .008f, .014f, 1), RedL(1.f, .035f, .04f, 1), Dim(.62f, .64f, .66f, 1), Dark(.006f, .007f, .008f, .72f), Dark2(.012f, .013f, .015f, .80f), Yel(1, .62f, .05f, 1);
	FLinearColor Al(FLinearColor C, float A) { C.A *= A; return C; }
	FString Tm(float T) { if (T > 9e5f) return TEXT("DNF"); T = FMath::Max(T, 0.f); const int32 Ms = FMath::RoundToInt(T * 1000); return FString::Printf(TEXT("%02d:%02d.%03d"), Ms / 60000, Ms / 1000 % 60, Ms % 1000); }
	struct FP
	{
		FSlateWindowElementList& O; const FGeometry& G; int32 L; float S; V2 Off; const FSlateBrush* B; float A = 1; V2 W;     // W = visible size in design units
		FSlateFontInfo F(EF f, float Px) const { static const FString D = FPaths::ProjectContentDir() / TEXT("StageData/Fonts/"); static const FString N[4] = { D + TEXT("BarlowSemiCondensed-SemiBold.ttf"), D + TEXT("BarlowSemiCondensed-Bold.ttf"), D + TEXT("BarlowSemiCondensed-Medium.ttf"), D + TEXT("Barlow-BlackItalic.ttf") }; return FSlateFontInfo(N[f], Px * .75f); }
		float Wd(const FString& T, EF f, float Px) const { return FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(T, F(f, Px)).X; }
		void Text(const FString& T, float X, float Y, float Px, FLinearColor C = Wh, EF f = Semi, float Al_ = 0, float Track = 0) const
		{	// Y is the vertical centre; Al_ 0 left, .5 centre, 1 right
			FSlateFontInfo Fi = F(f, Px); Fi.LetterSpacing = int32(Track); const FVector2D M = FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(T, Fi); const V2 P(X - M.X * Al_, Y - M.Y * .5f);
			FSlateDrawElement::MakeText(O, L + 1, G.ToPaintGeometry(V2(M.X + 4, M.Y + 4), FSlateLayoutTransform(S, (P * S) + Off)), T, Fi, ESlateDrawEffect::None, Al(C, A));
		}
		void Poly(const TArray<V2>& P, FLinearColor C, const TArray<FLinearColor>* Cs = nullptr) const
		{
			TArray<FSlateVertex> V; TArray<SlateIndex> I; const FSlateRenderTransform& X = G.GetAccumulatedRenderTransform(); for (int32 k = 0; k < P.Num(); ++k) { FSlateVertex Q = FSlateVertex::Make<ESlateVertexRounding::Disabled>(X, V2(P[k] * S + Off), V2(0, 0), Al(Cs ? (*Cs)[k] : C, A).ToFColor(true)); V.Add(Q); } for (int32 k = 2; k < P.Num(); ++k) { I.Add(0); I.Add(k - 1); I.Add(k); }
			FSlateDrawElement::MakeCustomVerts(O, L, B->GetRenderingResource(), V, I, nullptr, 0, 0);
		}
		void Rect(float X, float Y, float W_, float H, FLinearColor C) const { Poly({ {X, Y}, {X + W_, Y}, {X + W_, Y + H}, {X, Y + H} }, C); }
		void Line(TArray<V2> P, FLinearColor C, float T) const { for (auto& Q : P) Q = Q * S + Off; FSlateDrawElement::MakeLines(O, L, G.ToPaintGeometry(), MoveTemp(P), ESlateDrawEffect::None, Al(C, A), true, T * S); }
		void Arc(V2 C, float R0, float R1, float A0, float A1, FLinearColor Co, int32 N = 48) const { for (int32 k = 0; k < N; ++k) { const float a = FMath::DegreesToRadians(FMath::Lerp(A0, A1, float(k) / N)), b = FMath::DegreesToRadians(FMath::Lerp(A0, A1, float(k + 1) / N)); const V2 p(FMath::Cos(a), FMath::Sin(a)), q(FMath::Cos(b), FMath::Sin(b)); Poly({ C + p * R0, C + p * R1, C + q * R1, C + q * R0 }, Co); } }
	};
	FString NoteText(const FPaceNote& N) { if (N.bCrest) return N.bJump ? TEXT("Jump") : TEXT("Crest"); const TCHAR* D = N.Dir > 0 ? TEXT("Right") : TEXT("Left"); return N.Severity == 0 ? FString::Printf(TEXT("Hairpin %s"), D) : FString::Printf(TEXT("%s %d"), D, N.Severity); }
	void Arrow(const FP& P, V2 C, float Sz, const FPaceNote& N, FLinearColor Co)
	{
		TArray<V2> L; if (N.bCrest) { for (int k = 0; k <= 12; ++k) L.Add(C + V2((k / 6.f - 1) * Sz, -FMath::Exp(-FMath::Square((k / 6.f - 1) * 2)) * Sz * .9f + Sz * .4f)); P.Line(L, Co, 6); return; }
		const float Turn = N.Severity == 0 ? 175 : FMath::Lerp(120.f, 30.f, (N.Severity - 1) / 5.f), D = N.Dir; V2 Q = C + V2(-D * Sz * .5f, Sz); L.Add(Q); Q.Y -= Sz * .8f; L.Add(Q); float A = 0; const int32 K = 10; const float St = Sz * (N.Severity == 0 ? .19f : .15f); for (int k = 0; k < K; ++k) { A += Turn / K; Q += V2(FMath::Sin(FMath::DegreesToRadians(A)) * D, -FMath::Cos(FMath::DegreesToRadians(A))) * St; L.Add(Q); }
		const V2 Dv(FMath::Sin(FMath::DegreesToRadians(A)) * D, -FMath::Cos(FMath::DegreesToRadians(A))), Nn(-Dv.Y, Dv.X); P.Line(L, Co, 7); P.Poly({ Q + Dv * Sz * .62f, Q + Nn * Sz * .42f, Q - Nn * Sz * .42f }, Co);
	}
	void Logo(const FP& P, float X, float Y, float K)
	{
		P.Text(TEXT("APEX"), X, Y, 128 * K, Wh, Ital, 0, -10); const float W = P.Wd(TEXT("APEX"), Ital, 128 * K) * .985f; P.Poly({ {X - 14 * K, Y + 50 * K}, {X + 30 * K, Y + 22 * K}, {X + W * .47f, Y - 6 * K}, {X + W * .43f, Y + 6 * K}, {X + 40 * K, Y + 34 * K} }, RedL); P.Poly({ {X + W * .70f, Y + 1 * K}, {X + W * .86f, Y - 24 * K}, {X + W + 24 * K, Y - 56 * K}, {X + W * .90f, Y - 10 * K} }, RedL);
		P.Text(TEXT("RALLY"), X + W * .5f, Y + 82 * K, 52 * K, Wh, Med, .5f, 340); P.Text(TEXT("MOUNTAIN STAGES"), X + W * .5f, Y + 128 * K, 19 * K, Wh, Semi, .5f, 330);
	}
	void Key(const FP& P, const TCHAR* K, const TCHAR* T, float& X, float Y) { const float Wt = P.Wd(T, Semi, 30); X -= Wt; P.Text(T, X, Y, 30); const float Wk = P.Wd(K, Semi, 22) + 18; X -= Wk + 14; P.Rect(X, Y - 17, Wk, 34, FLinearColor(.88f, .88f, .86f, .95f)); P.Text(K, X + Wk / 2, Y, 22, FLinearColor(.02f, .02f, .02f, 1), Bold, .5f); X -= 34; }
}
void SRallyHud::Construct(const FArguments& A)
{
	Game = A._Game; White = *FCoreStyle::Get().GetBrush("WhiteBrush"); SetVisibility(EVisibility::HitTestInvisible); SetCanTick(false); ForceVolatile(true);
	const FRallyStage& St = FRallyStage::Get(); FBox2f B(ForceInit); for (int32 i = 0; i < St.Points.Num(); i += 12) { const V2 Q(St.Points[i].P.Y, -St.Points[i].P.X); Map.Add(Q); B += Q; } const float K = FMath::Min(262 / B.GetSize().X, 172 / B.GetSize().Y); for (auto& Q : Map) Q = (Q - B.GetCenter()) * K;
}
int32 SRallyHud::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const
{
	auto* Pc = Game.IsValid() ? Cast<ARallyPlayerController>(Game->GetWorld()->GetFirstPlayerController()) : nullptr; const bool bPad = Pc && Pc->bPad;
	auto* M = Game.Get(); const FRallyStage& St = FRallyStage::Get(); if (!M || !M->Car || !St.bValid || ((M->Phase == ERally::Menu || M->Car->bTv) && !M->bHud)) return Layer; const V2 Sz(G.GetLocalSize()); const float S = Sz.Y / 1152.f; FP P{ Out, G, Layer + 1, S, V2(0, 0), &White }; P.W = Sz / S; const float R = P.W.X, Bt = 1152; const FRallyState C = M->Car->State(); const float Sp = M->Car->SpeedKmh();
	const float RT = FPlatformTime::Seconds() - GStartTime; const FString Name = St.Name;
	auto Menu = [&](float X, float Y) { const auto It = M->MenuItems(); for (int32 i = 0; i < It.Num(); ++i, Y += 54) { const bool Sel = i == M->MenuSel; if (Sel) { TArray<FLinearColor> Cs{ Al(Wh, .97f), Al(Wh, .18f), Al(Wh, .18f), Al(Wh, .97f) }; P.Poly({ {X - 22, Y - 23}, {X + 330, Y - 23}, {X + 330, Y + 23}, {X - 22, Y + 23} }, Wh, &Cs); P.Rect(X - 24, Y - 23, 7, 46, RedL); } P.Text(It[i], X, Y, 30, Sel ? FLinearColor(.015f, .015f, .02f, 1) : Wh, Semi); } };
	if (M->Phase == ERally::Menu)
	{
		{ TArray<FLinearColor> Cs{ FLinearColor(0, 0, 0, .50f), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, .50f) }; P.Poly({ {0, 0}, {760, 0}, {560, Bt}, {0, Bt} }, Wh, &Cs); }
		Logo(P, 78, 158, 1); Menu(87, 376); P.L += 2;
		P.Rect(R - 454, 34, 350, 62, Dark); P.Rect(R - 454, 34, 5, 62, RedL); P.Text(TEXT("J. MARTIN"), R - 434, 51, 23); P.Text(M->Best > 0 ? TEXT("Personal best  ") + Tm(M->Best) : TEXT("No time set yet"), R - 434, 78, 20, Dim); P.Text(TEXT("#27"), R - 118, 65, 34, Yel, Ital, 1);
		float Y = 150; P.Rect(R - 454, Y - 22, 350, 36, Dark2); P.Text(St.Code + TEXT("  ") + Name + TEXT("   TARGET TIMES"), R - 440, Y - 4, 21); int32 k = 1; for (auto& B : M->Board()) { Y += 36; P.Rect(R - 454, Y - 20, 350, 33, B.bMe ? Al(Red, .8f) : Dark); P.Text(FString::FromInt(k++), R - 436, Y - 3, 20, Dim); P.Text(B.Name, R - 404, Y - 3, 21); P.Text(Tm(B.Time), R - 116, Y - 3, 21, Wh, Semi, 1); }
		P.Rect(28, 1082, 74, 45, Al(FLinearColor(.12f, .12f, .12f, 1), .75f)); P.Rect(28, 1082, 3, 45, RedL); P.Text(TEXT("SS07"), 66, 1105, 25, Wh, Semi, .5f); P.Text(TEXT("RIDGE CLIMB  -  GRAVEL  -  GOLDEN HOUR"), 118, 1105, 30); float X = R - 78; Key(P, bPad ? TEXT("A") : TEXT("Enter"), TEXT("SELECT"), X, 1095); Key(P, bPad ? TEXT("D-pad") : TEXT("W/S"), TEXT("MOVE"), X, 1095); P.Text(TEXT("v0.1  UNREAL ENGINE 5"), R - 28, 1139, 17, Dim, Med, 1);
	}
	else if (M->bHud)
	{
		// ---- stage and map
		P.Poly({ {55, 38}, {402, 38}, {395, 96}, {318, 172}, {55, 172} }, Dark); P.Line({ {56, 74}, {56, 47}, {64, 39}, {116, 39} }, Wh, 4); P.Text(St.Code, 74, 74, 57, Wh, Bold); P.Poly({ {218, 64}, {262, 43}, {240, 64}, {252, 63}, {226, 70} }, RedL); P.Text(Name, 74, 120, 29); P.Line({ {56, 140}, {345, 140} }, Al(Wh, .15f), 1); P.Poly({ {74, 163}, {82, 150}, {87, 157}, {91, 151}, {97, 163} }, Wh); P.Text(FString::Printf(TEXT("%.2f km"), St.Length / 1000), 103, 157, 21);
		P.Poly({ {55, 181}, {370, 181}, {370, 318}, {380, 330}, {380, 402}, {322, 449}, {55, 449} }, Dark); P.Line({ {56, 194}, {64, 183} }, Wh, 3); P.Text(TEXT("TIME"), 74, 200, 21); P.Text(Tm(M->Time + M->Penalty), 273, 200, 22, Wh, Semi, 1); P.Text(TEXT("SPLIT"), 74, 224, 21); P.Text(M->bHasSplit ? FString::Printf(TEXT("%+.3f"), M->LastSplitDelta) : TEXT("--.---"), 273, 224, 22, !M->bHasSplit ? Dim : M->LastSplitDelta > 0 ? RedL : FLinearColor(.12f, .85f, .25f, 1), Semi, 1);
		const V2 Mc(216, 328); TArray<V2> Ln; const int32 Cur = FMath::Clamp(int32((C.Dist + St.Lead) / 12), 0, Map.Num() - 1); for (auto& Q : Map) Ln.Add(Q + Mc); P.Line(Ln, FLinearColor(0, 0, 0, .6f), 10); P.Line(Ln, Al(Wh, .42f), 3.2f); if (Cur > 1) { TArray<V2> Dn(Ln.GetData(), Cur + 1); P.Line(Dn, Wh, 4.2f); } P.L++; P.Arc(Ln[Cur], 0, 8, 0, 360, RedL, 16); P.Arc(Ln[Cur], 7, 9.5f, 0, 360, Wh, 16); P.L--;
		const float Pr = FMath::Clamp(C.Dist / St.Length, 0.f, 1.f); P.Rect(69, 430, 238, 4, Al(Wh, .22f)); P.Rect(69, 429, 238 * Pr, 6, Wh); P.Arc(V2(69 + 238 * Pr, 432), 0, 7, 0, 360, Wh, 16); for (float X : St.Splits) P.Rect(69 + 238 * X / St.Length, 424, 2, 16, RedL);
		// ---- next pace note
		int32 N = 0; while (N < St.Notes.Num() && St.Notes[N].End < C.Dist) ++N; const float Cx = R / 2 - 217;
		if (N < St.Notes.Num() && M->Phase == ERally::Racing)
		{
			const FPaceNote& Q = St.Notes[N]; const float D = FMath::Max(0.f, Q.Start - C.Dist); const bool Hard = !Q.bCrest && Q.Severity <= 3; P.Poly({ {Cx, 41}, {Cx + 428, 41}, {Cx + 428, 86}, {Cx + 396, 129}, {Cx + 23, 129}, {Cx, 104} }, Dark); P.Line({ {Cx + 1, 42}, {Cx + 1, 104}, {Cx + 24, 128}, {Cx + 24 + 370 * FMath::Clamp(1 - D / 200, 0.f, 1.f), 128} }, Hard ? RedL : Wh, 4);
			Arrow(P, V2(Cx + 54, 84), 24, Q, Hard ? FLinearColor(1, .25f, .2f, 1) : Wh); P.Text(NoteText(Q), Cx + 100, 72, 40); P.Text(D > 1 ? FString::Printf(TEXT("%d m"), FMath::RoundToInt(D / 5) * 5) : TEXT("NOW"), Cx + 414, 65, 30, Wh, Semi, 1); P.Text(!Q.Mod.IsEmpty() ? Q.Mod.ToUpper() : (N + 1 < St.Notes.Num() && St.Notes[N + 1].Start - Q.End < 35 ? TEXT("INTO ") + NoteText(St.Notes[N + 1]).ToUpper() : FString()), Cx + 101, 106, 23, Yel);
		}
		// ---- leaderboard
		{ float Y = 51; const float X = R - 433; P.Rect(X, 36, 378, 31, Dark2); P.Text(St.Code + (M->bDemo ? TEXT("   AUTOPILOT") : TEXT("")), X + 13, Y, 22); int32 k = 1; for (auto& B : M->Board()) { Y += 34; P.Rect(X, Y - 14, 378, 31, Dark); if (B.bMe) { P.Rect(X, Y - 14, 38, 31, Wh); P.Rect(X - 2, Y - 14, 4, 31, RedL); P.Rect(X + 38, Y + 14, 340, 3, RedL); } P.Text(FString::FromInt(k++), X + 20, Y + 2, 20, B.bMe ? FLinearColor(0, 0, 0, 1) : Wh, Semi, .5f); P.Poly({ {X + 57, Y - 5}, {X + 71, Y - 7}, {X + 68, Y + 1}, {X + 62, Y + 2}, {X + 60, Y + 9}, {X + 56, Y + 9} }, B.bMe ? Wh : RedL); P.Text(B.Name, X + 77, Y + 2, 21); P.Text(Tm(B.Time), X + 367, Y + 2, 21, Wh, Semi, 1); } }
		// ---- co-driver list
		if (M->Phase == ERally::Racing || M->Phase == ERally::Countdown) { P.Poly({ {55, 968}, {68, 953}, {324, 953}, {324, 1094}, {55, 1094} }, Dark); P.Line({ {56, 968}, {69, 954} }, Wh, 3); P.Text(TEXT("CO-DRIVER"), 76, 967, 19); for (int32 k = 0; k < 3 && N + k < St.Notes.Num(); ++k) { const float Y = 998 + k * 37.f; const auto& Q = St.Notes[N + k]; P.Line({ {56, Y - 18}, {323, Y - 18} }, Al(Wh, .13f), 1); if (k == 0) P.Line({ {76, Y - 7}, {69, Y}, {76, Y + 7} }, Wh, 3); P.Text(NoteText(Q), 88, Y, 24, k == 2 ? Dim : Wh); P.Text(k == 0 ? FString::FromInt(FMath::RoundToInt(FMath::Max(0.f, Q.Start - C.Dist) / 10) * 10) : (Q.Mod.IsEmpty() ? FString::FromInt(FMath::RoundToInt((Q.Start - St.Notes[N + k - 1].End) / 10) * 10) : Q.Mod), 311, Y, 22, k == 2 ? Dim : Wh, Semi, 1); } }
		// ---- dial
		const V2 D(R - 215, 941); const float A0 = 137, A1 = 403, Rl = FMath::Clamp(C.Rpm / 8000, 0.f, 1.f), An = FMath::Lerp(A0, A1, Rl); P.Arc(D, 0, 158, 0, 360, FLinearColor(0, 0, 0, .52f), 60); P.Arc(D, 118, 136, A0, A1, FLinearColor(.13f, .14f, .15f, .85f)); P.Arc(D, 118, 136, FMath::Lerp(A0, A1, .5f), A1, FLinearColor(.18f, .004f, .006f, .95f)); if (Rl > .5f) P.Arc(D, 116, 138, FMath::Lerp(A0, A1, .5f), An, Rl > .92f && FMath::Fmod(RT, .12f) < .06f ? Wh : RedL); P.Arc(D, 144, 152, A0, FMath::Lerp(A0, A1, .5f), FLinearColor(.35f, .36f, .38f, .7f)); P.Arc(D, 144, 152, FMath::Lerp(A0, A1, .5f), A1, RedL);
		for (int32 k = 0; k <= 40; ++k) { const float a = FMath::DegreesToRadians(FMath::Lerp(A0, A1, k / 40.f)); const V2 d(FMath::Cos(a), FMath::Sin(a)); P.Line({ D + d * (k % 5 ? 129.f : 122.f), D + d * 137.f }, Al(Wh, k % 5 ? .5f : .95f), k % 5 ? 1.2f : 2.5f); } { const float a = FMath::DegreesToRadians(An); const V2 d(FMath::Cos(a), FMath::Sin(a)); P.Line({ D + d * 100.f, D + d * 140.f }, Wh, 4); }
		P.Text(FString::FromInt(FMath::RoundToInt(Sp)), D.X, D.Y - 22, 84, Wh, Bold, .5f); P.Text(TEXT("km/h"), D.X, D.Y + 30, 25, Wh, Med, .5f); P.Poly({ {D.X - 28, D.Y + 56}, {D.X + 34, D.Y + 56}, {D.X + 28, D.Y + 106}, {D.X - 34, D.Y + 106} }, FLinearColor(0, 0, 0, .8f)); P.Line({ {D.X - 28, D.Y + 56}, {D.X + 34, D.Y + 56}, {D.X + 28, D.Y + 106}, {D.X - 34, D.Y + 106}, {D.X - 28, D.Y + 56} }, Wh, 2.5f); P.Text(C.Gear == 0 ? TEXT("R") : FString::FromInt(C.Gear), D.X, D.Y + 81, 40, Wh, Bold, .5f);
		// ---- boost strip and lamps
		{ const float X = R - 472, Y = 1057; P.Poly({ {X, Y}, {X + 392, Y}, {X + 378, Y + 46}, {X, Y + 46} }, Dark); P.Text(TEXT("ABS"), X + 38, Y + 23, 20, C.AbsActive > 0 ? Yel : Dim, Bold, .5f); for (int32 k = 0; k < 14; ++k) { const float x = X + 90 + k * 16.f; const bool On = k < C.Boost * 14; P.Poly({ {x + 9, Y + 11}, {x + 21, Y + 11}, {x + 12, Y + 36}, {x, Y + 36} }, On ? (k < 2 ? Wh : RedL) : FLinearColor(.12f, .12f, .13f, .8f)); } P.Text(TEXT("BOOST"), X + 345, Y + 23, 18, Dim, Semi, .5f); }
		// ---- damage: only shown once something is broken
		{
			const FRallyHealth& H = M->Car->Health; float Worst = FMath::Min3(H.Engine, H.Steering, H.Gearbox); Worst = FMath::Min3(Worst, H.Cooling, M->Car->Structure); for (int i = 0; i < 4; ++i) Worst = FMath::Min3(Worst, H.Susp[i], H.Tyre[i]); auto Hc = [](float V) { return V > .85f ? FLinearColor(.55f, .57f, .6f, .9f) : V > .5f ? FLinearColor(1, .55f, .04f, 1) : RedL; };
			if (Worst < .86f && M->Phase == ERally::Racing)
			{
				const float X = 350, Y = 953; P.Poly({ {X, Y}, {X + 236, Y}, {X + 236, Y + 126}, {X + 222, Y + 141}, {X, Y + 141} }, Dark); const V2 O(X + 52, Y + 71); const FLinearColor Bc = Hc(M->Car->Structure); P.Line({ O + V2(-19, 46), O + V2(-21, -30), O + V2(-13, -50), O + V2(13, -50), O + V2(21, -30), O + V2(19, 46), O + V2(-19, 46) }, Bc, 3); P.Rect(O.X - 12, O.Y - 40, 24, 20, Al(Hc(FMath::Min(H.Engine, H.Cooling)), .85f)); P.Line({ O + V2(-15, -8), O + V2(15, -8), O + V2(12, 28), O + V2(-12, 28), O + V2(-15, -8) }, Al(Bc, .7f), 2);
				for (int i = 0; i < 4; ++i) P.Rect(O.X + ((i & 1) ? 22 : -32), O.Y + (i < 2 ? -37 : 17), 10, 23, Hc(FMath::Min(H.Susp[i], H.Tyre[i]))); const TPair<const TCHAR*, float> Rw[] = { {TEXT("ENGINE"), H.Engine}, {TEXT("COOLING"), H.Cooling}, {TEXT("STEERING"), H.Steering}, {TEXT("GEARBOX"), H.Gearbox}, {TEXT("CHASSIS"), M->Car->Structure} }; float y = Y + 19; for (auto& W : Rw) { P.Text(W.Key, X + 100, y, 17, Dim); P.Rect(X + 172, y - 3, 52, 6, FLinearColor(.1f, .1f, .1f, 1)); P.Rect(X + 172, y - 3, 52 * W.Value, 6, Hc(W.Value)); y += 26; }
			}
		}
		if (M->SplitShow > 0) { const float a = FMath::Min(1.f, M->SplitShow); P.Rect(R / 2 - 150, 160, 300, 62, Al(M->LastSplitDelta > 0 ? Red : FLinearColor(.01f, .30f, .06f, 1), .85f * a)); P.Text(FString::Printf(TEXT("SPLIT %d"), M->NextSplit), R / 2 - 130, 191, 26, Al(Wh, a)); P.Text(FString::Printf(TEXT("%+.2f"), M->LastSplitDelta), R / 2 + 132, 191, 40, Al(Wh, a), Bold, 1); }
		if (M->Phase == ERally::Countdown) { const int32 n = FMath::Clamp(FMath::CeilToInt(M->Count), 1, 5); P.Text(FString::FromInt(n), R / 2, 400, 230, Al(Wh, .95f), Ital, .5f); for (int k = 0; k < 5; ++k) P.Rect(R / 2 - 170 + k * 70, 540, 58, 14, k < 6 - n ? RedL : FLinearColor(.1f, .1f, .1f, .7f)); P.Text(bPad ? TEXT("RT / LT  throttle, brake     L stick  steer     B  handbrake     Y  camera     R stick  look     View  reset (+5s)") : TEXT("W/S  throttle, brake     A/D  steer     SPACE  handbrake     C  camera     MOUSE  look     R  reset (+5s)"), R / 2, 600, 24, Al(Wh, .85f), Semi, .5f); }
		if (M->Msg > 0) P.Text(M->MsgText, R / 2, 330, 74, Al(Wh, FMath::Min(1.f, M->Msg * 2)), Ital, .5f);
		if (!M->bPaused && M->Phase < ERally::Finished) { float X = R - 32; Key(P, bPad ? TEXT("Menu") : TEXT("Esc"), TEXT("PAUSE"), X, 1134); }
	}
	if (M->bPaused || M->Phase >= ERally::Finished)
	{
		P.L += 5; if (M->bPaused) P.Rect(0, 0, R, Bt, FLinearColor(0, 0, 0, .45f)); const float X = R / 2 - 330, Y = 330; P.Poly({ {X, Y}, {X + 660, Y}, {X + 660, Y + 420}, {X + 625, Y + 455}, {X, Y + 455} }, FLinearColor(.006f, .007f, .008f, .88f)); P.Rect(X, Y, 6, 455, RedL); P.L++;
		P.Text(M->bPaused ? TEXT("PAUSED") : M->Phase == ERally::Retired ? TEXT("RETIRED") : TEXT("STAGE COMPLETE"), X + 36, Y + 56, 62, Wh, Ital);
		if (!M->bPaused) { const bool F = M->Phase == ERally::Finished; int32 Ps = 1; for (auto& B : M->Board()) { if (B.bMe) break; ++Ps; } P.Text(F ? Tm(M->Time + M->Penalty) : TEXT("Terminal damage"), X + 36, Y + 125, 54, F ? Wh : RedL, Bold); if (F) P.Text(FString::Printf(TEXT("P%d"), Ps), X + 620, Y + 125, 74, Ps == 1 ? Yel : Wh, Ital, 1); P.Text(F ? (M->bNewBest ? FString(TEXT("NEW PERSONAL BEST")) : M->Penalty > 0 ? FString::Printf(TEXT("Includes %.0f s of penalties"), M->Penalty) : TEXT("Best  ") + Tm(M->Best)) : FString::Printf(TEXT("%.1f km of %.2f km"), C.Dist / 1000, St.Length / 1000), X + 38, Y + 176, 26, M->bNewBest ? Yel : Dim); } else P.Text(bPad ? TEXT("Y camera    LB/RB shift    press R stick to look back    View reset") : TEXT("C camera    T auto/manual, Q/E shift    B look back    H hide HUD"), X + 38, Y + 120, 24, Dim);
		Menu(X + 60, Y + 260); P.L += 2;
	}
	if (M->Fade > 0) { P.L += 4; P.Rect(0, 0, R, Bt, FLinearColor(0, 0, 0, FMath::Min(1.f, M->Fade * 1.3f))); }
	return P.L + 3;
}

// ---- in-car displays, painted into one texture: driver display on top, co-driver screen below
class SDash : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SDash) {} SLATE_END_ARGS() FDashData D; void Construct(const FArguments&) {}
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(768, 768); }
	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& O, int32 L, const FWidgetStyle&, bool) const override
	{
		FP P{ O, G, L, 1, V2(0, 0), FCoreStyle::Get().GetBrush("GenericWhiteBox") }; const FLinearColor Bk(.0015f, .0015f, .002f, 1), Gn(.05f, .75f, .16f, 1), Gy(.10f, .10f, .11f, 1), Or(1, .30f, .02f, 1); P.Rect(0, 0, 768, 768, Bk);
		const float Rp = FMath::Clamp(D.Rpm / 7600, 0.f, 1.f); for (int32 i = 0; i < 24; ++i) { const float X = 60 + i * 27; const bool On = Rp * 24 > i; P.Rect(X, 22, 24, 34, On ? (Rp > .93f ? Wh : i > 18 ? RedL : i > 12 ? FLinearColor(.95f, .06f, .03f, 1) : Red) : Gy * .5f); }
		P.Text(TEXT("RPM"), 384, 72, 20, Dim, Bold, .5f); P.Rect(20, 88, 728, 2, Red); P.Text(D.Gear == 0 ? TEXT("R") : FString::FromInt(D.Gear), 384, 166, 158, Wh, Bold, .5f);
		P.Rect(286, 246, 196, 96, Gy * .55f); P.Rect(286, 246, 196, 3, Dim); P.Text(FString::FromInt(D.Speed), 384, 290, 70, Wh, Bold, .5f); P.Text(TEXT("KM/H"), 384, 329, 18, Dim, Bold, .5f);
		auto Row = [&](float X, float Y, const TCHAR* K, const FString& V, FLinearColor C, float Bar) { P.Text(K, X, Y - 13, 19, Dim, Bold); P.Text(V, X + 212, Y - 9, 34, C, Bold, 1); P.Rect(X, Y + 13, 212, 7, Gy); P.Rect(X, Y + 13, 212 * FMath::Clamp(Bar, 0.f, 1.f), 7, C); };
		const float Eng = D.Water > 112 ? 1 : 0; Row(26, 122, TEXT("WATER"), FString::Printf(TEXT("%d"), int32(D.Water)), Eng ? RedL : Wh, D.Water / 130); Row(26, 182, TEXT("OIL"), FString::Printf(TEXT("%.1f"), 1.2f + Rp * 3.6f), Wh, .2f + Rp * .7f); Row(26, 242, TEXT("BOOST"), FString::Printf(TEXT("%.2f"), D.Boost), Or, D.Boost / 1.6f); Row(26, 302, TEXT("BRAKE"), FString::Printf(TEXT("%d"), int32(D.Brake * 100)), RedL, D.Brake);
		Row(530, 122, TEXT("STAGE"), FString::Printf(TEXT("%.2f"), D.Km), Wh, D.Km / 6.42f); Row(530, 182, TEXT("TYRES"), FString::Printf(TEXT("%d"), int32(D.Tyre * 100)), D.Tyre < .5f ? RedL : Gn, D.Tyre); Row(530, 242, TEXT("STEER"), FString::Printf(TEXT("%d"), int32(D.SteerHp * 100)), D.SteerHp < .6f ? RedL : Gn, D.SteerHp); Row(530, 302, TEXT("ENGINE"), FString::Printf(TEXT("%d"), int32(D.EngineHp * 100)), D.EngineHp < .6f ? RedL : Gn, D.EngineHp);
		P.Rect(20, 354, 728, 3, Red); const float Y0 = 400; P.Rect(0, Y0, 768, 368, FLinearColor(.004f, .005f, .007f, 1)); P.Rect(0, Y0, 768, 52, Red); P.Text(TEXT("SS07  RIDGE CLIMB"), 24, Y0 + 27, 32, Wh, Bold); P.Text(FString::Printf(TEXT("%.2f KM"), D.Km), 744, Y0 + 27, 32, Wh, Bold, 1); P.Text(Tm(D.Time), 384, Y0 + 320, 60, Wh, Bold, .5f);
		const FRallyStage& St = FRallyStage::Get(); const float Di = D.Km * 1000; for (const FPaceNote& N : St.Notes) if (N.Start > Di - 5) { Arrow(P, V2(110, Y0 + 160), 66, N, Wh); P.Text(NoteText(N), 226, Y0 + 130, 78, Wh, Bold); P.Text(FString::Printf(TEXT("%d m"), int32(FMath::Max(0.f, N.Start - Di) / 5) * 5), 226, Y0 + 210, 62, Yel, Bold); P.Rect(24, Y0 + 262, 720, 14, Gy); P.Rect(24, Y0 + 262, 720 * (1 - FMath::Clamp((N.Start - Di) / 200, 0.f, 1.f)), 14, Gn); break; }
		return L + 2;
	}
};
void DrawDash(UTextureRenderTarget2D* RT, const FDashData& D)
{
	static TSharedPtr<SDash> W; static FWidgetRenderer* R = nullptr; if (!RT || !FSlateApplication::IsInitialized()) return; if (!W) { W = SNew(SDash); R = new FWidgetRenderer(true, true); } W->D = D; R->DrawWidget(RT, W.ToSharedRef(), FVector2D(RT->SizeX, RT->SizeY), 0.f);
}
