#pragma once
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "RallyCar.h"
#include "RallyGame.generated.h"
class USoundBase; class UAudioComponent; class SRallyHud;

enum class ERally : uint8 { Menu, Countdown, Racing, Finished, Retired };
struct FBoardRow { FString Name; float Time; bool bMe; };

UCLASS() class APEXRALLY_API ARallyPlayerController : public APlayerController
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override; virtual void PlayerTick(float Dt) override; FRallyInput Drive; bool bPad = false, bNavHeld = false;
private:
	float Steer = 0, Thr = 0, Brk = 0; FRallyKeys Keys;
};
UCLASS() class APEXRALLY_API ARallyGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	ARallyGameMode(); virtual void StartPlay() override; virtual void Tick(float Dt) override; virtual void EndPlay(const EEndPlayReason::Type R) override;
	void Menu(); void GrowGrass(const FVector& At); void StartStage(); void ResetCar(); void NextCam(); void TogglePause(); void Select(); void MenuMove(int32 D); void Back();
	static bool OnDeck();         // running on a Steam Deck (Steam says so in the environment, under Proton too)
	void ApplyGfx(); void KeyBot(float Dt); float KeyPace = 0; FRallyKeyBot Bot; TArray<FString> MenuItems() const; TArray<FBoardRow> Board() const; float RivalTime(int32 I, float Dist) const; float BenchAt(float D) const;
	UPROPERTY() TObjectPtr<ARallyCar> Car; ERally Phase = ERally::Menu; bool bPaused = false, bAuto = true, bVoice = true, bDemo = false, bHud = true; FString DumpTo; int32 DumpN = 0;
	float Time = 0, Penalty = 0, Count = 0, Best = 0, SplitDelta = 0, SplitShow = 0, FlipT = 0, Msg = 0, Fade = 1, Wet = 0; int32 MenuDist = 5750, Gfx = 1 /* 0 fast, 1 balanced, 2 ultra, 3 handheld */, MenuSel = 0, NextSplit = 0, NextNote = 0, CamPref = 0; FString MsgText; TArray<float> MySplits, BestSplits; float LastSplitDelta = 0; bool bHasSplit = false, bNewBest = false;
private:
	void Say(const FString& Name, bool bNow = false); void Finish(bool bOut); void RunScript(float Dt); void Save(); void Load();
	UPROPERTY() TObjectPtr<UAudioComponent> Voice; TArray<FString> Queue; TArray<float> Bench; TSharedPtr<SRallyHud> Hud; FRallyDriver Driver; float DemoPace = .95f; double CrashSaid = 0; bool bPunctSaid = false; int32 LastCount = 9; float EndT = 0;
	TArray<FString> Script; float ScriptWait = 0;
};
