modded class MissionGameplay
{
	override void OnInit()
	{
		super.OnInit();
		FluxRegistry.Register(new FluxRuntimeModule());
	}

	override void OnMissionStart()
	{
		super.OnMissionStart();
		// A new mission may load a different world/config set.
		FluxConfigCache.Invalidate();
	}
};
