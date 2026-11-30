// Feature flags are resolved by name. Unknown flags default to enabled so a
// new module is on unless the user disables it explicitly.
class FluxFeatureFlags
{
	protected static ref map<string,bool> s_Flags = new map<string,bool>();

	static void Set(string name, bool enabled)
	{
		if (!s_Flags)
			s_Flags = new map<string,bool>();
		s_Flags.Set(name, enabled);
		FluxLog.Debug("flag " + name + " = " + string.Format("%1", enabled));
	}

	static bool Get(string name)
	{
		if (!s_Flags || !s_Flags.Contains(name))
			return true;
		return s_Flags.Get(name);
	}

	static bool IsEnabled(string name)
	{
		return Get(name);
	}

	static void Clear()
	{
		if (s_Flags)
			s_Flags.Clear();
	}
};
