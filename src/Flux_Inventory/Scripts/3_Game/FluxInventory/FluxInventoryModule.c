class FluxInventoryModule extends FluxModule
{
	override string GetName()
	{
		return "inventory";
	}

	override bool OnInit()
	{
		FluxLog.Info("inventory module ready (snapshot diffing helper)");
		return super.OnInit();
	}

	override void OnFrame(float timeslice)
	{
		super.OnFrame(timeslice);
		FluxCounters.Inc("inventory.frames");
	}
};
