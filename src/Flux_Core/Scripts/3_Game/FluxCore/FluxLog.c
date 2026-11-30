// Minimal logging facade. Print() is the only guaranteed sink available to
// client scripts; verbose output is opt-in through FluxConfig.
class FluxLog
{
	protected static bool s_Verbose = false;

	static void SetVerbose(bool verbose)
	{
		s_Verbose = verbose;
	}

	static bool IsVerbose()
	{
		return s_Verbose;
	}

	static void Info(string message)
	{
		Print("[Flux] " + message);
	}

	static void Warn(string message)
	{
		Print("[Flux][WARN] " + message);
	}

	static void Error(string message)
	{
		Print("[Flux][ERROR] " + message);
	}

	static void Debug(string message)
	{
		if (s_Verbose)
			Print("[Flux][DBG] " + message);
	}
};
