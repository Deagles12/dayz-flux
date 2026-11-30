// Monotonic counters used by modules and the diagnostics dump. Counters are
// intentionally cheap: one map lookup + increment per event.
class FluxCounters
{
	protected static ref map<string,int> s_Values = new map<string,int>();

	static void Inc(string key)
	{
		if (!s_Values)
			s_Values = new map<string,int>();
		int current = s_Values.Get(key);
		s_Values.Set(key, current + 1);
	}

	static void Add(string key, int amount)
	{
		if (!s_Values)
			s_Values = new map<string,int>();
		int current = s_Values.Get(key);
		s_Values.Set(key, current + amount);
	}

	static int Get(string key)
	{
		if (!s_Values)
			return 0;
		return s_Values.Get(key);
	}

	static void Reset()
	{
		if (s_Values)
			s_Values.Clear();
	}

	static int Count()
	{
		if (!s_Values)
			return 0;
		return s_Values.Count();
	}

	static void Dump()
	{
		if (!s_Values)
			return;
		Print("[Flux] counters (" + string.Format("%1", s_Values.Count()) + " keys):");
		foreach (string key, int value : s_Values)
		{
			Print("[Flux]   " + key + " = " + string.Format("%1", value));
		}
	}
};
