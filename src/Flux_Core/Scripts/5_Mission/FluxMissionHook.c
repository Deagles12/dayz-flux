// Client lifecycle hook for Flux Core.
//
// This is the single per-frame entry point for the platform. It is guarded by
// a count check so a vanilla install with Flux installed but no modules pays
// one integer comparison per frame. It never changes the frequency of
// MissionGameplay.OnUpdate or the vanilla body.
modded class MissionGameplay
{
	override void OnInit()
	{
		super.OnInit();
		FluxConfig.Get();
		FluxLog.Info(FluxVersion.Banner() + " ready");
	}

	override void OnUpdate(float timeslice)
	{
		super.OnUpdate(timeslice);

		if (FluxRegistry.Count() > 0)
			FluxRegistry.TickAll(timeslice);

		if (FluxFrameScheduler.Count() > 0)
			FluxFrameScheduler.Tick(GetGame().GetTime());
	}

	override void OnMissionFinish()
	{
		FluxRegistry.ShutdownAll();
		FluxFrameScheduler.Clear();
		FluxConfigCache.Invalidate();
		super.OnMissionFinish();
	}
};
