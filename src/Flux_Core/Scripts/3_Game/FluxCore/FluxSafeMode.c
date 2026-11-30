// Safe mode disables every module except Core itself. It is a manual switch
// (config or console) because Enforce Script cannot catch a script error.
class FluxSafeMode
{
	protected static bool s_Enabled = false;

	static bool IsEnabled()
	{
		return s_Enabled;
	}

	static void SetEnabled(bool enabled)
	{
		s_Enabled = enabled;
		if (enabled)
			FluxLog.Warn("safe mode enabled: feature modules will not initialise");
	}
};
