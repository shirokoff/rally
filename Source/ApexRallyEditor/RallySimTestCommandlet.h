#pragma once
#include "Commandlets/Commandlet.h"
#include "RallySimTestCommandlet.generated.h"
/** -run=RallySimTest : drives the stage headless with the real vehicle model and prints handling numbers. */
UCLASS() class URallySimTestCommandlet : public UCommandlet { GENERATED_BODY() public: virtual int32 Main(const FString& Params) override; };
