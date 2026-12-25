#pragma once
#include "Widgets/SLeafWidget.h"
#include "Fonts/SlateFontInfo.h"
class ARallyGameMode;
/** Whole interface, drawn as vectors in a 2048x1152 design space. */
class SRallyHud : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SRallyHud) {} SLATE_ARGUMENT(TWeakObjectPtr<ARallyGameMode>, Game) SLATE_END_ARGS()
	void Construct(const FArguments& A); virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(2048, 1152); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
private:
	TWeakObjectPtr<ARallyGameMode> Game; TArray<FVector2f> Map; FSlateBrush White;
};

struct FDashData { float Rpm = 0, Boost = 0, Brake = 0, Water = 90, Km = 0, Time = 0, Tyre = 1, SteerHp = 1, EngineHp = 1; int32 Gear = 1, Speed = 0; };
void DrawDash(class UTextureRenderTarget2D* RT, const FDashData& D);
