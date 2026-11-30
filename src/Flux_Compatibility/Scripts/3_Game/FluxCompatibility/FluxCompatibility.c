// Runtime compatibility surface.
//
// The authoritative compatibility checks (modded-class collisions, vanilla
// member existence) are static: `flux compatibility check`. This class only
// reports what is actually loaded at runtime and refuses to pretend otherwise.
class FluxCompatibility
{
	protected static string s_EngineVersion = "";
	protected static bool s_EngineChecked = false;

	static string GetEngineVersion()
	{
		if (!s_EngineChecked)
		{
			GetGame().GetVersion(s_EngineVersion);
			s_EngineChecked = true;
		}
		return s_EngineVersion;
	}

	// Target line is 1.30.x. A different major/minor logs a warning; it does not
	// forcibly disable modules, because only a runtime test can prove breakage.
	static bool IsTargetBuild()
	{
		string version = GetEngineVersion();
		return version.IndexOf("1.30") == 0;
	}

	static bool HasModule(string name)
	{
		return FluxRegistry.Find(name) != null;
	}

	static int CountModules()
	{
		return FluxRegistry.Count();
	}

	static void Report()
	{
		string version = GetEngineVersion();
		Print("[Flux] compatibility: engine=" + version
			+ " target=" + string.Format("%1", IsTargetBuild())
			+ " core=" + FluxVersion.Get()
			+ " modules=" + string.Format("%1", CountModules()));
		if (!IsTargetBuild())
			FluxLog.Warn("engine build differs from the 1.30 target; re-run the analyzer and benchmark before trusting results");
	}
};
