// Config is loaded once from $profile:Flux/flux.json. A missing file is not an
// error: defaults keep every module enabled. JsonFileLoader is the vanilla
// loader (3_Game/Tools/JsonFileLoader.c), so no custom parser is involved.
class FluxConfig
{
	protected static ref FluxConfigData s_Data;

	static FluxConfigData Get()
	{
		if (!s_Data)
		{
			s_Data = new FluxConfigData();
			Load();
			Apply(s_Data);
		}
		return s_Data;
	}

	static string GetPath()
	{
		return "$profile:Flux/flux.json";
	}

	static bool Load()
	{
		string path = GetPath();
		if (!FileExist(path))
		{
			FluxLog.Debug("no config at " + path + ", using defaults");
			return false;
		}

		FluxConfigData data = new FluxConfigData();
		string error;
		if (!JsonFileLoader<FluxConfigData>.LoadFile(path, data, error))
		{
			FluxLog.Warn("config load failed: " + error);
			return false;
		}

		s_Data = data;
		Apply(s_Data);
		FluxLog.Info("config loaded from " + path);
		return true;
	}

	static void Apply(FluxConfigData data)
	{
		if (!data)
			return;
		FluxSafeMode.SetEnabled(data.SafeMode);
		FluxLog.SetVerbose(data.VerboseLog);
		FluxFeatureFlags.Set("diagnostics", data.Diagnostics);
		for (int i = 0; i < data.DisabledModules.Count(); i++)
		{
			FluxFeatureFlags.Set(data.DisabledModules.Get(i), false);
		}
	}

	static void Reload()
	{
		s_Data = null;
		Get();
	}
};
