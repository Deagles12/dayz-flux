class FluxUIModule extends FluxModule
{
	override string GetName()
	{
		return "ui";
	}

	override bool OnInit()
	{
		FluxLog.Info("ui module ready (idempotent binders + per-layout widget cache)");
		return super.OnInit();
	}

	override void OnFrame(float timeslice)
	{
		super.OnFrame(timeslice);
		FluxCounters.Inc("ui.frames");
	}
};
