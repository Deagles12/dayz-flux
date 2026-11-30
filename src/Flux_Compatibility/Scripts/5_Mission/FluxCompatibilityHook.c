modded class MissionGameplay
{
	override void OnInit()
	{
		super.OnInit();
		FluxRegistry.Register(new FluxCompatibilityModule());
	}
};
