// Bounded cache for immutable config reads.
//
// Only use for values that cannot change while a mission is running. Invalidate
// explicitly on mission start/finish or world change; the Core mission hook does
// this automatically. Do not cache per-entity values here.
class FluxConfigCache
{
	protected static ref map<string,string> s_Strings = new map<string,string>();
	protected static ref map<string,int> s_Ints = new map<string,int>();
	protected static ref map<string,float> s_Floats = new map<string,float>();
	protected static int s_Hits = 0;
	protected static int s_Misses = 0;

	static string GetString(string configPath)
	{
		if (!s_Strings)
			s_Strings = new map<string,string>();
		if (s_Strings.Contains(configPath))
		{
			s_Hits++;
			return s_Strings.Get(configPath);
		}
		s_Misses++;
		string value = GetGame().ConfigGetString(configPath);
		s_Strings.Set(configPath, value);
		return value;
	}

	static int GetInt(string configPath)
	{
		if (!s_Ints)
			s_Ints = new map<string,int>();
		if (s_Ints.Contains(configPath))
		{
			s_Hits++;
			return s_Ints.Get(configPath);
		}
		s_Misses++;
		int value = GetGame().ConfigGetInt(configPath);
		s_Ints.Set(configPath, value);
		return value;
	}

	static float GetFloat(string configPath)
	{
		if (!s_Floats)
			s_Floats = new map<string,float>();
		if (s_Floats.Contains(configPath))
		{
			s_Hits++;
			return s_Floats.Get(configPath);
		}
		s_Misses++;
		float value = GetGame().ConfigGetFloat(configPath);
		s_Floats.Set(configPath, value);
		return value;
	}

	static bool Contains(string configPath)
	{
		return (s_Strings && s_Strings.Contains(configPath))
			|| (s_Ints && s_Ints.Contains(configPath))
			|| (s_Floats && s_Floats.Contains(configPath));
	}

	static void Invalidate()
	{
		if (s_Strings)
			s_Strings.Clear();
		if (s_Ints)
			s_Ints.Clear();
		if (s_Floats)
			s_Floats.Clear();
		s_Hits = 0;
		s_Misses = 0;
		FluxLog.Debug("config cache invalidated");
	}

	static int GetHits()
	{
		return s_Hits;
	}

	static int GetMisses()
	{
		return s_Misses;
	}

	static float GetHitRate()
	{
		int total = s_Hits + s_Misses;
		if (total <= 0)
			return 0.0;
		return (float)s_Hits / (float)total;
	}

	static string Stats()
	{
		return string.Format("config cache: hits=%1 misses=%2 rate=%3",
			s_Hits, s_Misses, GetHitRate());
	}
};
