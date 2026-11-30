class FluxEffectsModule extends FluxModule
{
	override string GetName()
	{
		return "effects";
	}

	override bool OnInit()
	{
		FluxLog.Info("effects module ready (bounded effect dedupe gate)");
		return super.OnInit();
	}

	override void OnFrame(float timeslice)
	{
		super.OnFrame(timeslice);
		FluxCounters.Inc("effects.frames");
	}
};
