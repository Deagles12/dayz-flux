modded class MissionGameplay
{
	override void OnInit()
	{
		super.OnInit();
		FluxRegistry.Register(new FluxEffectsModule());
	}

	override void OnMissionFinish()
	{
		FluxEffectGate.Reset();
		super.OnMissionFinish();
	}
};
