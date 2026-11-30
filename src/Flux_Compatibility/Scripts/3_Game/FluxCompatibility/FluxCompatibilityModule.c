class FluxCompatibilityModule extends FluxModule
{
	override string GetName()
	{
		return "compatibility";
	}

	override bool OnInit()
	{
		FluxCompatibility.Report();
		return super.OnInit();
	}
};
