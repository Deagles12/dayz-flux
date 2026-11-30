class FluxRuntimeModule extends FluxModule
{
	override string GetName()
	{
		return "runtime";
	}

	override bool OnInit()
	{
		FluxLog.Info("runtime module ready (config cache + dirty state + scheduler helpers)");
		return super.OnInit();
	}

	override void OnFrame(float timeslice)
	{
		super.OnFrame(timeslice);
		FluxCounters.Inc("runtime.frames");
	}
};
