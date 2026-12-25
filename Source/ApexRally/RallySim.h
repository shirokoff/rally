#pragma once
#include "CoreMinimal.h"

/** Everything about the car that can be tuned. SI units. */
struct FSurface;
struct FRallyTune
{
	float Mass = 1300, Ixx = 520, Iyy = 1750, Izz = 1950;
	float AxF = 1.29f, AxR = -1.28f, Track = .815f, Radius = .325f, CGz = .46f;
	float Travel = .27f, MountZ = .498f;                                   // suspension top above ground plane at ride height
	float SpringF = 34000, SpringR = 31000, Bump = 2600, Rebound = 3900, ArbF = 9000, ArbR = 13000;
	float WheelI = 1.25f, PeakSlip = .13f, PeakAngle = .19f, ShapeC = 1.36f; // gravel: broad peak, keeps ~85 % when sliding
	float Gears[6] = { -14.f, 14.2f, 10.0f, 7.45f, 5.85f, 4.75f };        // index 0 = reverse
	float Redline = 7600, Idle = 1500, PeakTorque = 440, ShiftTime = .09f;
	float BrakeF = 1750, BrakeR = 1300, HandBrake = 2900, MaxSteer = .62f;
	float DragA = .62f, Down = 1.15f;
	float AssistTurn = 1.05f, AssistSlide = .22f, AssistYaw = 4.f, AssistMax = 6.f, AssistAlign = .62f;                       // sim-cade help
};
struct FRallyInput { float Throttle = 0, Brake = 0, Steer = 0, Hand = 0; int32 Shift = 0; bool bAuto = true, bHold = false, bAssist = true; };
/** Mechanical condition, 1 = perfect. Written by the damage system, read by the sim. */
struct FRallyHealth { float Engine = 1, Turbo = 1, Gearbox = 1, Brakes = 1, Steering = 1, Cooling = 1; float Susp[4] = { 1,1,1,1 }, Tyre[4] = { 1,1,1,1 }, Toe[4] = { 0,0,0,0 }; };
struct FWheelState { float Omega = 0, Comp = 0, Load = 0, SlipX = 0, SlipY = 0, Slide = 0, Steer = 0; bool bGround = false; float Loose = 0; bool bRoad = true; FVector Contact = FVector::ZeroVector; };
struct FRallyState
{
	FWheelState W[4];                                                       // FL FR RL RR
	float Rpm = 1500, Boost = 0, Steer = 0, ShiftT = 0, SpeedFwd = 0, Load = 0, SlipAngle = 0, AirTime = 0, LastAir = 0, Lateral = 0, Dist = 0, AbsActive = 0; int32 Gear = 1, TrackIdx = -1;
};

/** Raycast-suspension AWD rally car. Pure maths: give it a rigid body state, get back force and torque. */
class APEXRALLY_API FRallySim
{
public:
	/** X = centre of mass (m), R = orientation, V/Om = velocities (m/s, rad/s, world). */
	void Step(float Dt, const FVector& X, const FQuat& R, const FVector& V, const FVector& Om, const FRallyInput& In, const FRallyHealth& Hp, FVector& Force, FVector& Torque);
	/** Suspension length for a wheel; also used by the render thread side to place wheels exactly. */
	static bool Contact(const FRallyTune& T, int32 W, const FVector& X, const FQuat& R, int32 Idx, float& Len, FVector& Pt, FVector& N, struct FSurface& S);
	static FVector HubLocal(const FRallyTune& T, int32 W, float Len) { return FVector(W < 2 ? T.AxF : T.AxR, (W & 1) ? T.Track : -T.Track, T.MountZ - T.CGz - Len); }
	void Reset() { S = FRallyState(); }
	FRallyTune T; FRallyState S;
private:
	float TorqueCurve(float Rpm) const; float PrevLen[4] = { -1,-1,-1,-1 };
};
