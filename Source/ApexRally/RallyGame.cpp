#include "RallyGame.h"
#include "RallyStage.h"
#include "RallyHud.h"
#include "RallyFX.h"
#include "Components/AudioComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/SpectatorPawn.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sound/SoundWave.h"
#include "UnrealClient.h"
#include "UObject/UObjectIterator.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "AudioMixerBlueprintLibrary.h"
#include "Widgets/SWeakWidget.h"
#include "Scalability.h"
#include "HAL/FileManager.h"
#include "GameFramework/GameUserSettings.h"
#include "DynamicRHI.h"
#include "RHIStats.h"
#include "LandscapeProxy.h"
#include "EngineUtils.h"

static const TCHAR* RivalNames[4] = { TEXT("A. LINDQVIST"), TEXT("M. DUVAL"), TEXT("T. HAAPALA"), TEXT("R. OKAFOR") }; static const float RivalPace[4] = { 1.035f, 1.07f, 1.115f, 1.19f };

// ------------------------------------------------------------------------------------------------ input
void ARallyPlayerController::BeginPlay() { Super::BeginPlay(); bPad = ARallyGameMode::OnDeck(); bShouldPerformFullTickWhenPaused = true; SetInputMode(FInputModeGameOnly()); bShowMouseCursor = false; }
void ARallyPlayerController::PlayerTick(float Dt)
{
	Super::PlayerTick(Dt); auto* G = GetWorld()->GetAuthGameMode<ARallyGameMode>(); if (!G || !G->Car) return; auto Dn = [this](FKey K) { return IsInputKeyDown(K); }; auto Hit = [this](FKey K) { return WasInputKeyJustPressed(K); };
	if (Hit(EKeys::Escape) || Hit(EKeys::Gamepad_Special_Right)) G->Back(); const bool bMenu = G->Phase == ERally::Menu || G->bPaused || G->Phase >= ERally::Finished;
	// the on-screen prompts follow whatever was used last
	if (Hit(EKeys::Gamepad_DPad_Up) || Hit(EKeys::Gamepad_DPad_Down) || Hit(EKeys::Gamepad_FaceButton_Bottom) || Hit(EKeys::Gamepad_FaceButton_Top) || Hit(EKeys::Gamepad_Special_Right)) bPad = true; else if (Hit(EKeys::Enter) || Hit(EKeys::W) || Hit(EKeys::S) || Hit(EKeys::Up) || Hit(EKeys::Down)) bPad = false;
	const float NavY = GetInputAnalogKeyState(EKeys::Gamepad_LeftY); if (FMath::Abs(NavY) < .3f) bNavHeld = false; else if (bMenu && !bNavHeld && FMath::Abs(NavY) > .6f) { bNavHeld = bPad = true; G->MenuMove(NavY > 0 ? -1 : 1); }
	if (bMenu) { if (Hit(EKeys::Up) || Hit(EKeys::W) || Hit(EKeys::Gamepad_DPad_Up)) G->MenuMove(-1); if (Hit(EKeys::Down) || Hit(EKeys::S) || Hit(EKeys::Gamepad_DPad_Down)) G->MenuMove(1); if (Hit(EKeys::Enter) || Hit(EKeys::SpaceBar) || Hit(EKeys::Gamepad_FaceButton_Bottom)) G->Select(); Drive = FRallyInput(); return; }
	if (Hit(EKeys::C) || Hit(EKeys::Gamepad_FaceButton_Top)) G->NextCam(); if (Hit(EKeys::R) || Hit(EKeys::BackSpace) || Hit(EKeys::Gamepad_Special_Left)) G->ResetCar(); if (Hit(EKeys::H)) G->bHud = !G->bHud; if (Hit(EKeys::T)) G->bAuto = !G->bAuto; G->Car->bLookBack = Dn(EKeys::B) || Dn(EKeys::Gamepad_RightThumbstick);
	{	// look around: mouse, wheel to zoom, or the right stick
		float Mx = 0, My = 0; GetInputMouseDelta(Mx, My); static const bool bScripted = FCString::Strifind(FCommandLine::Get(), TEXT("RallyScript=")) != nullptr; if (bScripted) Mx = My = 0;      // a real mouse must not disturb test runs
		auto Ax = [this](FKey K) { const float V = GetInputAnalogKeyState(K); return FMath::Abs(V) < .18f ? 0.f : FMath::Sign(V) * FMath::Square((FMath::Abs(V) - .18f) / .82f); }; const float Rx = Ax(EKeys::Gamepad_RightX), Ry = Ax(EKeys::Gamepad_RightY); const bool bStick = Rx != 0 || Ry != 0;
		G->Car->Look(Mx * 2.4f + Rx * 190 * Dt, My * 1.9f + Ry * 110 * Dt, (Hit(EKeys::MouseScrollUp) ? 1 : 0) - (Hit(EKeys::MouseScrollDown) ? 1 : 0), bStick, Dt);
	}
	const float Sp = G->Car->VelocityMS().Size(), PadS = GetInputAnalogKeyState(EKeys::Gamepad_LeftX), PadT = GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis), PadB = GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis);
	const float KS = (Dn(EKeys::D) || Dn(EKeys::Right) ? 1.f : 0.f) - (Dn(EKeys::A) || Dn(EKeys::Left) ? 1.f : 0.f), KT = Dn(EKeys::W) || Dn(EKeys::Up) ? 1.f : 0.f, KB = Dn(EKeys::S) || Dn(EKeys::Down) ? 1.f : 0.f;
	if (FMath::Abs(PadS) > .12f || PadT > .05f || PadB > .05f) bPad = true; else if (KS != 0 || KT > 0 || KB > 0) bPad = false;
	if (bPad) { const float A = FMath::Clamp((FMath::Abs(PadS) - .10f) / .88f, 0.f, 1.f); Steer = FMath::FInterpTo(Steer, FMath::Sign(PadS) * FMath::Pow(A, 1.5f), Dt, 16); Thr = PadT; Brk = PadB; }
	else
	{	Keys.Update(KS, KT, KB, Sp, Dt); Steer = Keys.Steer; Thr = Keys.Thr; Brk = Keys.Brk; }
	Drive.Steer = Steer; Drive.Throttle = Thr; Drive.Brake = Brk; Drive.Hand = Dn(EKeys::SpaceBar) || Dn(EKeys::Gamepad_FaceButton_Right) ? 1 : 0; Drive.bAuto = G->bAuto; Drive.Shift = (Hit(EKeys::E) || Hit(EKeys::Gamepad_RightShoulder) ? 1 : 0) - (Hit(EKeys::Q) || Hit(EKeys::Gamepad_LeftShoulder) ? 1 : 0);
	if (bPad) { const float Sh = FMath::Clamp(G->Car->Audio01(), 0.f, 1.f); PlayDynamicForceFeedback(Sh, .05f, true, true, true, true); }
}
// ------------------------------------------------------------------------------------------------ flow
ARallyGameMode::ARallyGameMode() { PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.bTickEvenWhenPaused = true; PlayerControllerClass = ARallyPlayerController::StaticClass(); DefaultPawnClass = nullptr; }
void ARallyGameMode::StartPlay()
{
	// the gates only need to be seen by the camera, so that looking around doesn't end up inside a post; the car still passes them as before
	for (TObjectIterator<UInstancedStaticMeshComponent> It; It; ++It) if (It->GetWorld() == GetWorld() && It->GetStaticMesh() && It->GetStaticMesh()->GetName().Contains(TEXT("gate_"))) { It->SetCollisionObjectType(ECC_WorldStatic); It->SetCollisionEnabled(ECollisionEnabled::QueryOnly); }
	// there is no resolution option in the menu, so always fill the display at its own resolution, whatever an earlier test run left in the saved settings
	if (FString R; !GIsEditor && !OnDeck() && !FParse::Value(FCommandLine::Get(), TEXT("ResX="), R) && !FParse::Param(FCommandLine::Get(), TEXT("windowed")))
	{ auto* G = GEngine->GetGameUserSettings(); const FIntPoint D = G->GetDesktopResolution(); if (D.X > 0 && (G->GetScreenResolution() != D || G->GetFullscreenMode() != EWindowMode::WindowedFullscreen || !G->IsVSyncEnabled())) { G->SetScreenResolution(D); G->SetFullscreenMode(EWindowMode::WindowedFullscreen); G->SetVSyncEnabled(true); G->ApplySettings(false); } }
	Super::StartPlay(); Load(); FString T; if (FFileHelper::LoadFileToString(T, *(FPaths::ProjectContentDir() / TEXT("StageData/bench.txt")))) { TArray<FString> L; T.ParseIntoArrayLines(L); for (auto& S : L) Bench.Add(FCString::Atof(*S)); }
	Car = GetWorld()->SpawnActor<ARallyCar>(ARallyCar::StaticClass(), FTransform(FVector(0, 0, 60000))); auto* PC = GetWorld()->GetFirstPlayerController(); if (PC && Car) { PC->Possess(Car); PC->SetViewTarget(Car); }
	Voice = NewObject<UAudioComponent>(this); Voice->bAllowSpatialization = false; Voice->bIsUISound = true; Voice->bAutoDestroy = false; Voice->RegisterComponent();
	if (GEngine && GEngine->GameViewport) { SAssignNew(Hud, SRallyHud).Game(this); GEngine->GameViewport->AddViewportWidgetContent(Hud.ToSharedRef(), 10); }
	Menu();
 FString Sc; if (FParse::Value(FCommandLine::Get(), TEXT("RallyScript="), Sc, false)) { Sc.TrimQuotesInline(); Sc.ParseIntoArray(Script, TEXT(";")); ScriptWait = 2; }
}
void ARallyGameMode::EndPlay(const EEndPlayReason::Type R) { if (Hud && GEngine && GEngine->GameViewport) GEngine->GameViewport->RemoveViewportWidgetContent(Hud.ToSharedRef()); Hud.Reset(); Super::EndPlay(R); }
bool ARallyGameMode::OnDeck() { static const bool b = FPlatformMisc::GetEnvironmentVariable(TEXT("SteamDeck")) == TEXT("1") || FParse::Param(FCommandLine::Get(), TEXT("deck")); return b; }
void ARallyGameMode::Load() { if (OnDeck()) Gfx = 3; GConfig->GetFloat(TEXT("ApexRally"), TEXT("Best"), Best, GGameUserSettingsIni); GConfig->GetInt(TEXT("ApexRally"), TEXT("Cam"), CamPref, GGameUserSettingsIni); GConfig->GetInt(TEXT("ApexRally"), TEXT("Gfx"), Gfx, GGameUserSettingsIni); Gfx = FMath::Clamp(Gfx, 0, 3); ApplyGfx(); GConfig->GetBool(TEXT("ApexRally"), TEXT("Auto"), bAuto, GGameUserSettingsIni); GConfig->GetBool(TEXT("ApexRally"), TEXT("Voice"), bVoice, GGameUserSettingsIni); TArray<FString> S; GConfig->GetArray(TEXT("ApexRally"), TEXT("Splits"), S, GGameUserSettingsIni); for (auto& X : S) BestSplits.Add(FCString::Atof(*X)); }
void ARallyGameMode::Save() { GConfig->SetFloat(TEXT("ApexRally"), TEXT("Best"), Best, GGameUserSettingsIni); GConfig->SetInt(TEXT("ApexRally"), TEXT("Cam"), CamPref, GGameUserSettingsIni); GConfig->SetInt(TEXT("ApexRally"), TEXT("Gfx"), Gfx, GGameUserSettingsIni); GConfig->SetBool(TEXT("ApexRally"), TEXT("Auto"), bAuto, GGameUserSettingsIni); GConfig->SetBool(TEXT("ApexRally"), TEXT("Voice"), bVoice, GGameUserSettingsIni); TArray<FString> S; for (float X : BestSplits) S.Add(FString::SanitizeFloat(X)); GConfig->SetArray(TEXT("ApexRally"), TEXT("Splits"), S, GGameUserSettingsIni); GConfig->Flush(false, GGameUserSettingsIni); }
float ARallyGameMode::BenchAt(float D) const { if (Bench.Num() < 2) return D / 25.f; const float F = FMath::Clamp(D / 20.f, 0.f, Bench.Num() - 1.001f); const int32 I = int32(F); return FMath::Lerp(Bench[I], Bench[I + 1], F - I); }
float ARallyGameMode::RivalTime(int32 I, float D) const { const float L = FRallyStage::Get().Length; return BenchAt(D) * RivalPace[I] + 1.6f * FMath::Sin(D / L * 9 + I * 2.1f) * FMath::Sin(PI * D / L); }
TArray<FBoardRow> ARallyGameMode::Board() const
{
	TArray<FBoardRow> R; const float D = Phase >= ERally::Finished || Phase == ERally::Menu ? FRallyStage::Get().Length : FMath::Clamp(Car->State().Dist, 0.f, FRallyStage::Get().Length); for (int32 i = 0; i < 4; ++i) R.Add({ RivalNames[i], RivalTime(i, D), false });
	if (Phase == ERally::Menu) { if (Best > 0) R.Add({ TEXT("J. MARTIN"), Best, true }); } else R.Add({ TEXT("J. MARTIN"), Phase == ERally::Retired ? 1e6f : Time + Penalty, true }); R.StableSort([](const FBoardRow& A, const FBoardRow& B) { return A.Time < B.Time; }); return R;
}
void ARallyGameMode::ApplyGfx()
{
	static const TCHAR* Lv[4] = { TEXT("scalability 2|r.ScreenPercentage 50|r.Nanite.MaxPixelsPerEdge 6|r.Shadow.Virtual.NonNanite.IncludeInCoarsePages 0|r.Shadow.Virtual.SMRT.RayCountDirectional 4|r.Shadow.Virtual.Clipmap.LastLevel 18|r.Shadow.Virtual.UseFarShadowCulling 1|r.Lumen.DiffuseIndirect.Allow 0|r.Lumen.Reflections.Allow 0|r.Shadow.Virtual.ResolutionLodBiasDirectional 1.5|r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving 2"),
		TEXT("scalability 2|r.ScreenPercentage 57|r.Nanite.MaxPixelsPerEdge 5|r.Shadow.Virtual.NonNanite.IncludeInCoarsePages 0|r.Shadow.Virtual.SMRT.RayCountDirectional 4|r.Shadow.Virtual.Clipmap.LastLevel 18|r.Shadow.Virtual.UseFarShadowCulling 1|r.Lumen.DiffuseIndirect.Allow 1|r.Lumen.Reflections.Allow 1|r.Shadow.Virtual.ResolutionLodBiasDirectional 1.4|r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving 2"),
		TEXT("scalability 3|r.ScreenPercentage 67|r.Nanite.MaxPixelsPerEdge 3|r.Shadow.Virtual.SMRT.RayCountDirectional 8|r.Shadow.Virtual.Clipmap.LastLevel 22|r.Lumen.DiffuseIndirect.Allow 1|r.Lumen.Reflections.Allow 1|r.Shadow.Virtual.ResolutionLodBiasDirectional 0|r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving 0.5"),
		TEXT("scalability 1|r.ScreenPercentage 60|r.Nanite.MaxPixelsPerEdge 6|r.Shadow.Virtual.NonNanite.IncludeInCoarsePages 0|r.Shadow.Virtual.SMRT.RayCountDirectional 2|r.Shadow.Virtual.Clipmap.LastLevel 17|r.Shadow.Virtual.UseFarShadowCulling 1|r.Lumen.DiffuseIndirect.Allow 0|r.Lumen.Reflections.Allow 0|r.Shadow.Virtual.ResolutionLodBiasDirectional 2|r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving 2.5") };
	TArray<FString> C; FString(Lv[Gfx]).ParseIntoArray(C, TEXT("|")); for (auto& X : C)
	{	// set directly: a Shipping build doesn't take everything through the console
		FString N, V; if (!X.Split(TEXT(" "), &N, &V)) continue;
		if (N == TEXT("scalability")) { Scalability::FQualityLevels Q; Q.SetFromSingleQualityLevel(FCString::Atoi(*V)); Scalability::SetQualityLevels(Q, true); }
		else if (auto* Var = IConsoleManager::Get().FindConsoleVariable(*N, false)) Var->Set(*V, ECVF_SetByConsole);
	}
}
TArray<FString> ARallyGameMode::MenuItems() const
{
	static const TCHAR* Cn[4] = { TEXT("CHASE"), TEXT("HIGH"), TEXT("COCKPIT"), TEXT("BONNET") };
	if (bPaused) return { TEXT("RESUME"), TEXT("RESTART STAGE"), TEXT("MAIN MENU") }; if (Phase >= ERally::Finished) return { TEXT("RESTART STAGE"), TEXT("MAIN MENU") };
	return { TEXT("START STAGE"), TEXT("WATCH AUTOPILOT"), FString::Printf(TEXT("CAMERA  %s"), Cn[CamPref & 3]), FString::Printf(TEXT("GEARBOX  %s"), bAuto ? TEXT("AUTO") : TEXT("MANUAL")), FString::Printf(TEXT("CO-DRIVER  %s"), bVoice ? TEXT("ON") : TEXT("OFF")), FString::Printf(TEXT("GRAPHICS  %s"), Gfx == 0 ? TEXT("FAST") : Gfx == 1 ? TEXT("BALANCED") : Gfx == 2 ? TEXT("ULTRA") : TEXT("HANDHELD")), TEXT("QUIT") };
}
void ARallyGameMode::MenuMove(int32 D) { const int32 N = MenuItems().Num(); MenuSel = (MenuSel + D + N) % N; }
void ARallyGameMode::Select()
{
	if (bPaused) { const int32 S = MenuSel; TogglePause(); if (S == 1) StartStage(); if (S == 2) Menu(); return; } if (Phase >= ERally::Finished) { if (EndT < 1) return; if (MenuSel == 0) StartStage(); else Menu(); return; }
	switch (MenuSel) { case 0: bDemo = false; StartStage(); break; case 1: bDemo = true; StartStage(); break; case 2: CamPref = (CamPref + 1) & 3; Save(); break; case 3: bAuto = !bAuto; Save(); break; case 4: bVoice = !bVoice; Save(); break; case 5: Gfx = (Gfx + 1) & 3; ApplyGfx(); Save(); break; default: UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false); }
}
void ARallyGameMode::Back() { if (Phase == ERally::Racing || Phase == ERally::Countdown) TogglePause(); else if (Phase >= ERally::Finished) Menu(); }
void ARallyGameMode::TogglePause() { bPaused = !bPaused; MenuSel = 0; UGameplayStatics::SetGamePaused(this, bPaused); if (Car) Car->bAudioOn = !bPaused; }
void ARallyGameMode::NextCam() { CamPref = (CamPref + 1) & 3; Car->SetCam(ERallyCam(CamPref)); Save(); }
// the engine grows grass over a second or so around a camera that has just jumped; do it at once, while the screen is black
void ARallyGameMode::GrowGrass(const FVector& At)
{
	const double T0 = FPlatformTime::Seconds(); for (TActorIterator<ALandscapeProxy> It(GetWorld()); It; ++It) It->UpdateGrass(TArray<FVector>{ At }, true);
	UE_LOG(LogTemp, Display, TEXT("RALLY grass grown in %.0f ms"), (FPlatformTime::Seconds() - T0) * 1000); Fade = 1.35f;
}
void ARallyGameMode::Menu()
{
	Phase = ERally::Menu; MenuSel = 0; bDemo = false; Queue.Reset(); Fade = 1; Car->Repair(); const float VA = 24; Car->PlaceAt(MenuDist, 0, VA + 34); const FTransform X(FRotator(0, VA, 0), Car->GetActorLocation());
	const FVector P = X.TransformPosition(FVector(-640, -105, 0)), Look = X.TransformPosition(FVector(300, -105, 118)); FVector Q = P; Q.Z = FRallyStage::Get().Height(P.X * .01, P.Y * .01) * 100 + 178; Car->MenuCam = FTransform((Look - Q).Rotation(), Q); Car->SetCam(ERallyCam::Menu); GrowGrass(Q);
}
void ARallyGameMode::StartStage()
{
	Phase = ERally::Countdown; Count = 5.6f; LastCount = 6; Time = Penalty = 0; NextSplit = NextNote = 0; MySplits.Reset(); bHasSplit = false; SplitShow = 0; bNewBest = false; bPunctSaid = false; Queue.Reset(); Voice->Stop(); Fade = 1; FlipT = 0; EndT = 0; Driver = FRallyDriver(); Driver.Pace = DemoPace; Msg = 0;
	Car->Repair(); Car->PlaceAt(0); Car->SetCam(ERallyCam(CamPref)); GrowGrass(FRallyStage::Get().PointAt(0) * 100 + FVector(0, 0, 200)); Say(TEXT("n00")); NextNote = 1;
}
void ARallyGameMode::ResetCar()
{
	if (Phase != ERally::Racing) return; const FRallyState S = Car->State(); Penalty += 5; Msg = 2.5f; MsgText = TEXT("RESET TO ROAD   +5.0"); Fade = 1; Car->PlaceAt(FMath::Clamp(S.Dist - 4, 0.f, FRallyStage::Get().Length - 5)); GrowGrass(FRallyStage::Get().PointAt(FMath::Max(0.f, S.Dist - 4)) * 100 + FVector(0, 0, 200)); for (float& T : Car->Health.Tyre) T = 1; bPunctSaid = false; Say(TEXT("reset"), true);
}
void ARallyGameMode::Say(const FString& N, bool bNow) { if (bNow) { Queue.Reset(); Voice->Stop(); } Queue.Add(N); }
void ARallyGameMode::Finish(bool bOut)
{
	Phase = bOut ? ERally::Retired : ERally::Finished; EndT = 0; MenuSel = 0; Car->OrbitT = FMath::DegreesToRadians(Car->GetActorRotation().Yaw + 150); if (!Car->bTv) Car->SetCam(ERallyCam::Orbit); Say(bOut ? TEXT("retire") : TEXT("finish"), true); const float T = Time + Penalty;
	if (!bOut && !bDemo && KeyPace <= 0 && (Best <= 0 || T < Best)) { Best = T; bNewBest = true; BestSplits = MySplits; Save(); }
}
void ARallyGameMode::Tick(float Dt)
{
	Super::Tick(Dt); RunScript(Dt); if (!Car) return; Car->StageTime = Time + Penalty; if (!bPaused) KeyBot(Dt); Fade = FMath::Max(0.f, Fade - FMath::Min(Dt, .05f) * 1.6f); Msg -= Dt; if (bPaused) return; const FRallyStage& St = FRallyStage::Get(); const FRallyState S = Car->State(); auto* PC = Cast<ARallyPlayerController>(GetWorld()->GetFirstPlayerController()); FRallyInput In = PC ? PC->Drive : FRallyInput();
	const FTransform X = Car->GetActorTransform(); if (bDemo) { In = Driver.Drive(*Car->Simulation(), X.TransformPosition(FVector(0, 0, 46)) * .01, X.GetRotation(), Car->VelocityMS(), Dt); }
	if (Phase == ERally::Countdown)
	{
		Count -= Dt; const int32 C = FMath::CeilToInt(Count); if (C < LastCount) { LastCount = C; if (C >= 1 && C <= 5) Say(FString::Printf(TEXT("c%d"), C)); } In.bHold = true; if (Count <= 0) { Phase = ERally::Racing; Say(TEXT("go"), true); Msg = 1.2f; MsgText = TEXT("GO!"); }
	}
	else if (Phase == ERally::Racing)
	{
		Time += Dt; SplitShow -= Dt; const float Sp = Car->VelocityMS().Size();
		if (NextSplit < St.Splits.Num() && S.Dist >= St.Splits[NextSplit]) { const float T = Time + Penalty; LastSplitDelta = T - (BestSplits.IsValidIndex(NextSplit) ? BestSplits[NextSplit] : RivalTime(0, St.Splits[NextSplit])); MySplits.Add(T); bHasSplit = true; SplitShow = 5; ++NextSplit; if (NextNote > 0) Say(LastSplitDelta < 0 ? TEXT("fast") : TEXT("slow")); }
		while (NextNote < St.Notes.Num() && St.Notes[NextNote].Start - S.Dist < FMath::Max(38.f, Sp * 3.4f + 12)) { if (St.Notes[NextNote].Start > S.Dist - 4) { if (Queue.Num() > 1) Queue.RemoveAt(0); Say(FString::Printf(TEXT("n%02d"), NextNote)); } ++NextNote; }
		const double Now = GetWorld()->GetTimeSeconds(); if (Car->Crash.Dv > 5 && Now - Car->Crash.Time < .1 && Now - CrashSaid > 6) { CrashSaid = Now; Say(Car->Crash.Dv > 9 ? TEXT("ouch1") : TEXT("ouch0"), true); }
		if (!bPunctSaid) for (float T : Car->Health.Tyre) if (T < 1) { bPunctSaid = true; Say(TEXT("punct"), true); Msg = 3; MsgText = TEXT("PUNCTURE"); break; }
		FlipT = X.GetUnitAxis(EAxis::Z).Z < .35f && Sp < 3 ? FlipT + Dt : 0; if (FlipT > 2.2f || FMath::Abs(S.Lateral) > 55 || X.GetLocation().Z < -5000) { FlipT = 0; ResetCar(); }
		if (Car->bRetired) Finish(true); else if (S.Dist >= St.Length) Finish(false);
	}
	else if (Phase >= ERally::Finished) { EndT += Dt; In = FRallyInput(); In.Brake = Car->VelocityMS().Size() > 1 ? .55f : 1; if (Phase == ERally::Finished) { const auto A = Driver.Drive(*Car->Simulation(), X.TransformPosition(FVector(0, 0, 46)) * .01, X.GetRotation(), Car->VelocityMS(), Dt); In.Steer = A.Steer; } if (Car->VelocityMS().Size() < 1.6f) In.bHold = true; }
	else { In = FRallyInput(); In.bHold = true; }
	Car->SetInput(In); if (PC) PC->Drive.Shift = 0;
	if (Queue.Num() && !Voice->IsPlaying()) { const FString N = Queue[0]; Queue.RemoveAt(0); if (bVoice) if (auto* W = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Audio/%s.%s"), *N, *N))) { Voice->SetSound(W); Voice->SetVolumeMultiplier(1.25f); Voice->Play(); } }
}
// test aids: real key events, and a bot that can only tap W A S D
static void Key(APlayerController* PC, const FKey& K, bool bDown) { if (PC && PC->IsInputKeyDown(K) != bDown) PC->InputKey(FInputKeyEventArgs::CreateSimulated(K, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f)); }
void ARallyGameMode::KeyBot(float Dt)
{
	auto* PC = Cast<ARallyPlayerController>(GetWorld()->GetFirstPlayerController()); if (KeyPace <= 0 || Phase != ERally::Racing || !PC) return; const FTransform X = Car->GetActorTransform(); Bot.D.Pace = KeyPace;
	Bot.Update(*Car->Simulation(), X.TransformPosition(FVector(0, 0, 46)) * .01, X.GetRotation(), Car->VelocityMS(), PC->Drive.Steer, Dt);
	Key(PC, EKeys::D, Bot.KS > 0); Key(PC, EKeys::A, Bot.KS < 0); Key(PC, EKeys::W, Bot.KT); Key(PC, EKeys::S, Bot.KB); Key(PC, EKeys::SpaceBar, Bot.KH);
}
// ------------------------------------------------------------------------------------------------ -RallyScript="demo;wait 5;shot a;quit"
// results of scripted runs also go to Saved/run.txt, as a Shipping build has no log
static void Note(const FString& S) { UE_LOG(LogTemp, Display, TEXT("RALLY %s"), *S); FFileHelper::SaveStringToFile(S + TEXT("\n"), *(FPaths::ProjectSavedDir() / TEXT("run.txt")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append); }
void ARallyGameMode::RunScript(float Dt)
{
	if (!DumpTo.IsEmpty()) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Movie") / FString::Printf(TEXT("%s_%05d.png"), *DumpTo, DumpN++), true, false);
	if (DumpN == 20) UE_LOG(LogTemp, Display, TEXT("RALLY dump %s dt %f"), *DumpTo, Dt);
	if (!Script.Num()) return; ScriptWait -= Dt; if (ScriptWait > 0) return; FString L = Script[0].TrimStartAndEnd(); Script.RemoveAt(0); TArray<FString> A; L.ParseIntoArrayWS(A); if (!A.Num()) return; auto F = [&](int32 I, float D = 0) { return A.IsValidIndex(I) ? FCString::Atof(*A[I]) : D; };
	if (A[0] == "wait") ScriptWait = F(1); else if (A[0] == "menu") { Car->Film.Kind = 0; Car->bTv = false; Menu(); } else if (A[0] == "start") { bDemo = false; StartStage(); } else if (A[0] == "demo") { DemoPace = F(1, .95f); bDemo = true; StartStage(); Count = .2f; } else if (A[0] == "cam") Car->Film.Kind = 0, Car->bTv = false, Car->SetCam(ERallyCam(int32(F(1)))); else if (A[0] == "manual") bDemo = false; else if (A[0] == "keybot") KeyPace = F(1, .9f); else if (A[0] == "key") Key(GetWorld()->GetFirstPlayerController(), FKey(*A[1]), F(2) > 0);
	else if (A[0] == "go") { Car->PlaceAt(F(1)); Car->Hull->SetPhysicsLinearVelocity(FRallyStage::Get().TangentAt(F(1)) * F(2) * 100); Time = BenchAt(F(1)) * 1.03f; NextNote = 0; while (NextNote < FRallyStage::Get().Notes.Num() && FRallyStage::Get().Notes[NextNote].Start < F(1)) ++NextNote; NextSplit = 0; while (NextSplit < FRallyStage::Get().Splits.Num() && FRallyStage::Get().Splits[NextSplit] < F(1)) ++NextSplit; }
	else if (A[0] == "dump") { DumpTo = A.IsValidIndex(1) ? A[1] : FString(); DumpN = 0; }
	else if (A[0] == "fixed") { FApp::SetUseFixedTimeStep(true); FApp::SetFixedDeltaTime(1. / F(1, 60)); GEngine->bUseFixedFrameRate = true; GEngine->FixedFrameRate = F(1, 60); UE_LOG(LogTemp, Display, TEXT("RALLY fixed step %f"), FApp::GetFixedDeltaTime()); }
	else if (A[0] == "tv") { const FRallyStage& St = FRallyStage::Get(); const FVector T = St.TangentAt(F(1)); FVector P = St.PointAt(F(1)) + FVector::CrossProduct(FVector::UpVector, T).GetSafeNormal() * F(2); P.Z = St.Height(P.X, P.Y) + F(3, 1.5); Car->MenuCam = FTransform(P * 100); Car->TvFov = F(4, 40); Car->bTv = true; Car->Film.Kind = 0; Car->SetCam(ERallyCam::Menu); }
	else if (A[0] == "view") { Car->bTv = false; const FVector P = FRallyStage::Get().PointAt(F(1)) * 100 + FVector(0, 0, F(2)); Car->MenuCam = FTransform(FRotator(F(4), F(3), 0), P); Car->SetCam(ERallyCam::Menu); }
	else if (A[0] == "hit") { const FTransform X = Car->GetActorTransform(); const FVector P(F(2), F(3), F(4)); Car->ApplyHit(F(1), X.TransformPosition(P), X.TransformVectorNoScale((FVector(0, 0, 60) - P).GetSafeNormal())); }
	else if (A[0] == "exec") { FString C = L.Mid(5); GetWorld()->GetFirstPlayerController()->ConsoleCommand(C); } else if (A[0] == "hud") bHud = F(1) > 0; else if (A[0] == "shot") { FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Shots") / A[1] + TEXT(".png"), true, false); ScriptWait = .4f; }
	else if (A[0] == "log") { const FRallyState S = Car->State(); extern ENGINE_API float GAverageFPS; Note(FString::Printf(TEXT("%s t%.2f d%.0f v%.0f lat%.1f z%.2f up%.2f fps %.0f struct %.2f eng %.2f gear%d rpm%.0f"), A.IsValidIndex(1) ? *A[1] : TEXT(""), Time, S.Dist, Car->SpeedKmh(), S.Lateral, Car->GetActorLocation().Z * .01 - FRallyStage::Get().Height(Car->GetActorLocation().X * .01, Car->GetActorLocation().Y * .01), Car->GetActorUpVector().Z, GAverageFPS, Car->Structure, Car->Health.Engine, S.Gear, S.Rpm)); }
	else if (A[0] == "rec") { if (F(1) > 0) UAudioMixerBlueprintLibrary::StartRecordingOutput(this, 60); else UAudioMixerBlueprintLibrary::StopRecordingOutput(this, EAudioRecordingExportType::WavFile, A.IsValidIndex(2) ? A[2] : TEXT("rally"), FPaths::ProjectSavedDir() / TEXT("Shots")); }
	else if (A[0] == "gfx") { Gfx = FMath::Clamp(int32(F(1)), 0, 3); ApplyGfx(); }
	else if (A[0] == "hide" && A.Num() > 1) { for (TObjectIterator<UInstancedStaticMeshComponent> It; It; ++It) if (It->GetWorld() == GetWorld() && It->GetStaticMesh() && It->GetStaticMesh()->GetName().StartsWith(A[1])) It->SetVisibility(false); }
	else if (A[0] == "cull" && A.Num() > 2) { for (TObjectIterator<UInstancedStaticMeshComponent> It; It; ++It) if (It->GetWorld() == GetWorld() && It->GetStaticMesh() && (A[1].EndsWith(TEXT("!")) ? It->GetStaticMesh()->GetName() == A[1].LeftChop(1) : It->GetStaticMesh()->GetName().StartsWith(A[1]))) { const int32 D = int32(FCString::Atof(*A[2]) * 100); It->SetCullDistances(D, D); } }
	else if (A[0] == "look") Car->Look(F(1), F(2), F(3), false, Dt);
	else if (A[0] == "trace") { if (F(1) > 0) { Car->Trace.Reset(); Car->bTrace = true; } else { Car->bTrace = false; FFileHelper::SaveStringToFile(Car->Trace, *(FPaths::ProjectSavedDir() / TEXT("trace.csv"))); } }
	else if (A[0] == "cv") { if (auto* V = IConsoleManager::Get().FindConsoleVariable(*A[1])) V->Set(F(2)); }
	else if (A[0] == "rig" || A[0] == "drone")      // rig|drone  from(3)  to(3)  look at(3)  fov from, to  seconds  f-stop
	{ auto& M = Car->Film; M = ARallyCar::FFilm(); M.Kind = A[0] == "rig" ? 1 : 2; M.A = FVector(F(1), F(2), F(3)); M.B = FVector(F(4), F(5), F(6)); M.Look = FVector(F(7), F(8), F(9)); M.Fov0 = F(10, 40); M.Fov1 = F(11, 40); M.Dur = F(12, 2); M.Stop = F(13, 4); Car->bTv = true; Car->SetCam(ERallyCam::Menu); }
	else if (A[0] == "uncap")      // for benchmarks: macOS only lets frames through faster than the display in real full screen
	{ auto* G = GEngine->GetGameUserSettings(); G->SetVSyncEnabled(false); G->SetFrameRateLimit(0); G->SetFullscreenMode(EWindowMode::Fullscreen); G->SetScreenResolution(FIntPoint(2560, 1440)); G->ApplyResolutionSettings(false); G->ApplyNonResolutionSettings(); ApplyGfx(); if (auto* V = IConsoleManager::Get().FindConsoleVariable(TEXT("r.VSync"))) V->Set(0, ECVF_SetByConsole); }
	else if (A[0] == "gpu") { static const auto* VS = IConsoleManager::Get().FindConsoleVariable(TEXT("r.VSync")); const FIntPoint R = GEngine->GameViewport->Viewport->GetSizeXY(); Note(FString::Printf(TEXT("gpu %s ms %.2f vsync %d mode %d size %dx%d build %s"), A.IsValidIndex(1) ? *A[1] : TEXT(""), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), VS ? VS->GetInt() : -1, int32(GEngine->GameViewport->Viewport->GetWindowMode()), R.X, R.Y, LexToString(FApp::GetBuildConfiguration()))); }
	else if (A[0] == "count") { Count = F(1); LastCount = FMath::CeilToInt(Count) + 1; }
	else if (A[0] == "pick") MenuMove(int32(F(1)));
	else if (A[0] == "slow") UGameplayStatics::SetGlobalTimeDilation(this, F(1, 1));
	else if (A[0] == "lookat") Note(FString::Printf(TEXT("look %s yaw %.1f pitch %.1f zoom %.2f v%.0f"), A.IsValidIndex(1) ? *A[1] : TEXT(""), Car->LookYaw, Car->LookPitch, Car->Zoom, Car->SpeedKmh()));
	else if (A[0] == "casters") { for (TObjectIterator<UPrimitiveComponent> It; It; ++It) if (It->GetWorld() == GetWorld() && It->IsRegistered() && It->CastShadow && (It->IsVisible() || It->bCastHiddenShadow)) { auto* M = Cast<UStaticMeshComponent>(*It); if (M && (!M->GetStaticMesh() || M->GetStaticMesh()->HasValidNaniteData())) continue; auto* I = Cast<UInstancedStaticMeshComponent>(*It); UE_LOG(LogTemp, Display, TEXT("RALLY caster %s %s %s n%d r%.0f m"), *It->GetClass()->GetName(), It->GetOwner() ? *It->GetOwner()->GetName() : TEXT("-"), M ? *M->GetStaticMesh()->GetName() : *It->GetName(), I ? I->GetInstanceCount() : 1, It->Bounds.SphereRadius * .01); } }
	else if (A[0] == "vars")
	{
		FString O = FString::Printf(TEXT("vars gfx %d build %s"), Gfx, LexToString(FApp::GetBuildConfiguration())); for (const TCHAR* N : { TEXT("sg.ShadowQuality"), TEXT("sg.TextureQuality"), TEXT("sg.EffectsQuality"), TEXT("sg.PostProcessQuality"), TEXT("sg.FoliageQuality"), TEXT("sg.ShadingQuality"), TEXT("sg.GlobalIlluminationQuality"), TEXT("sg.ReflectionQuality"), TEXT("sg.ViewDistanceQuality"), TEXT("sg.AntiAliasingQuality"), TEXT("r.ScreenPercentage"), TEXT("r.Nanite.MaxPixelsPerEdge"), TEXT("r.Shadow.Virtual.NonNanite.IncludeInCoarsePages"), TEXT("r.Shadow.Virtual.SMRT.RayCountDirectional"), TEXT("r.Shadow.Virtual.Clipmap.LastLevel"), TEXT("r.Shadow.Virtual.UseFarShadowCulling"), TEXT("r.Lumen.DiffuseIndirect.Allow"), TEXT("r.Lumen.Reflections.Allow"), TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectional"), TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving"), TEXT("r.Lumen.ScreenProbeGather.DownsampleFactor"), TEXT("r.Lumen.ScreenProbeGather.TracingOctahedronResolution"), TEXT("r.Lumen.Reflections.DownsampleFactor"), TEXT("r.Lumen.TraceMeshSDFs"), TEXT("r.VolumetricFog.GridPixelSize"), TEXT("r.VolumetricFog.GridSizeZ"), TEXT("r.TSR.History.ScreenPercentage"), TEXT("r.VSync"), TEXT("r.PSOPrecaching"), TEXT("r.RDG.ParallelExecute"), TEXT("r.RDG.ParallelDestruction") }) { auto* V = IConsoleManager::Get().FindConsoleVariable(N, false); O += FString::Printf(TEXT("\n  %s = %s"), N, V ? *V->GetString() : TEXT("MISSING")); } Note(O);
	}
	else if (A[0] == "quit") FPlatformMisc::RequestExit(false);
}
