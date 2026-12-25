#include "RallyStage.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"

const FRallyStage& FRallyStage::Get()
{
	static FRallyStage S; static bool bOnce = (S.Load(), true); (void)bOnce; return S;
}
void FRallyStage::Load()
{
	const FString Dir = FPaths::ProjectContentDir() / TEXT("StageData"); FString Txt; TSharedPtr<FJsonObject> J;
	if (!FFileHelper::LoadFileToString(Txt, *(Dir / TEXT("stage.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Txt), J)) { UE_LOG(LogTemp, Error, TEXT("Rally: stage.json missing")); return; }
	Name = J->GetStringField(TEXT("name")); Code = J->GetStringField(TEXT("code")); Length = J->GetNumberField(TEXT("length")); Lead = J->GetNumberField(TEXT("lead"));
	N = J->GetIntegerField(TEXT("n")); Cell = J->GetNumberField(TEXT("cell")); Half = J->GetNumberField(TEXT("half")); ZMin = J->GetNumberField(TEXT("zmin")); ZMax = J->GetNumberField(TEXT("zmax"));
	for (const auto& V : J->GetArrayField(TEXT("points"))) { const auto& A = V->AsArray(); Points.Add({ FVector(A[0]->AsNumber(), A[1]->AsNumber(), A[2]->AsNumber()), (float)A[3]->AsNumber(), (float)A[4]->AsNumber(), (float)A[5]->AsNumber() / 1000.f }); }
	for (const auto& V : J->GetArrayField(TEXT("splits"))) Splits.Add(V->AsNumber());
	for (const auto& V : J->GetArrayField(TEXT("notes"))) { auto O = V->AsObject(); FPaceNote P; P.Start = O->GetNumberField(TEXT("s")); P.End = O->GetNumberField(TEXT("e")); P.Dir = O->GetIntegerField(TEXT("dir")); P.Severity = O->GetIntegerField(TEXT("sev")); P.Radius = O->GetNumberField(TEXT("R")); P.Mod = O->GetStringField(TEXT("mod")); Notes.Add(P); }
	for (const auto& V : J->GetArrayField(TEXT("crests"))) { auto O = V->AsObject(); FPaceNote P; P.Start = O->GetNumberField(TEXT("s")); P.End = P.Start + 12; P.Dir = 0; P.Severity = 9; P.Radius = 0; P.bCrest = true; P.bJump = O->GetBoolField(TEXT("jump")); Notes.Add(P); }
	Notes.Sort([](const FPaceNote& A, const FPaceNote& B) { return A.Start < B.Start; });
	TArray<uint8> Raw; FFileHelper::LoadFileToArray(Raw, *(Dir / TEXT("height.bin"))); 
	if (Raw.Num() != N * N * 2) { UE_LOG(LogTemp, Error, TEXT("Rally: height.bin wrong size")); return; }
	H.SetNumUninitialized(N * N); FMemory::Memcpy(H.GetData(), Raw.GetData(), Raw.Num()); bValid = true;
}
double FRallyStage::Height(double X, double Y) const
{
	const double Fx = FMath::Clamp((X + Half) / Cell, 0., N - 1.001), Fy = FMath::Clamp((Y + Half) / Cell, 0., N - 1.001); const int32 Ix = (int32)Fx, Iy = (int32)Fy; const double U = Fx - Ix, V = Fy - Iy;
	const uint16* R = &H[Iy * N + Ix]; const double A = R[0], B = R[1], C = R[N], D = R[N + 1];
	const double Z = U > V ? A + (B - A) * U + (D - B) * V : A + (D - C) * U + (C - A) * V;      // landscape splits quads from corner to corner
	return ZMin + Z / 65535. * (ZMax - ZMin);
}
FVector FRallyStage::Normal(double X, double Y) const
{
	const double E = .35; return FVector(Height(X - E, Y) - Height(X + E, Y), Height(X, Y - E) - Height(X, Y + E), 2 * E).GetSafeNormal();
}
double FRallyStage::RoughHeight(double X, double Y, const FSurface& S) const
{
	const double A = FMath::Sin(X * 3.1 + 1.7 * FMath::Sin(Y * 1.9)) * FMath::Sin(Y * 2.7 + 1.3 * FMath::Sin(X * 1.3)), B = FMath::Sin(X * 7.9 + Y * 3.3) * FMath::Sin(Y * 8.7 - X * 2.1);
	return Height(X, Y) + S.Rough * (.7 * A + .3 * B);
}
int32 FRallyStage::Nearest(double X, double Y, int32 Hint) const
{
	int32 Lo = 0, Hi = Points.Num() - 1; if (Hint >= 0) { Lo = FMath::Max(0, Hint - 25); Hi = FMath::Min(Hi, Hint + 25); }
	int32 Best = Lo; double BD = 1e18; for (int32 i = Lo; i <= Hi; ++i) { const double D = FMath::Square(Points[i].P.X - X) + FMath::Square(Points[i].P.Y - Y); if (D < BD) { BD = D; Best = i; } }
	return Best;
}
void FRallyStage::Locate(double X, double Y, int32 I, float& Lat, float& Dist) const
{
	const FVector A = Points[FMath::Max(I - 1, 0)].P, B = Points[FMath::Min(I + 1, Points.Num() - 1)].P; const FVector2D T = FVector2D(B - A).GetSafeNormal(), O(X - Points[I].P.X, Y - Points[I].P.Y);
	Lat = T.X * O.Y - T.Y * O.X; Dist = I - Lead + FMath::Clamp(FVector2D::DotProduct(T, O), -1., 1.);
}
FSurface FRallyStage::Surface(float L, float HW, float Dist) const
{
	if (L < HW + .15f)
	{	// swept wheel tracks grip better than the loose gravel between and beside them
		const float Swept = FMath::Exp(-FMath::Square((L - .85f) / .45f)), Edge = FMath::Clamp((L - HW + 1.1f) / 1.1f, 0.f, 1.f);
		return { 1.00f + .05f * Swept - .13f * Edge, .012f + .02f * Edge, .007f + .010f * Edge, .55f + .45f * Edge, true };
	}
	const float T = FMath::Clamp((L - HW) / 2.f, 0.f, 1.f); return { FMath::Lerp(.84f, .66f, T), FMath::Lerp(.04f, .11f, T), FMath::Lerp(.018f, .040f, T), .8f - .3f * T, false };
}
FVector FRallyStage::PointAt(float D) const
{
	const float F = FMath::Clamp(D + Lead, 0.f, Points.Num() - 1.001f); const int32 I = (int32)F; return FMath::Lerp(Points[I].P, Points[I + 1].P, F - I);
}
FVector FRallyStage::TangentAt(float D) const { return (PointAt(D + 1.5f) - PointAt(D - 1.5f)).GetSafeNormal(); }
float FRallyStage::MaxSpeedAt(float D, float Mu) const
{
	const FStagePoint& S = SampleAt(D); return FMath::Sqrt(Mu * 9.81f / FMath::Max(FMath::Abs(S.Curv), .0009f));
}
