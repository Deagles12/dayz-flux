// Deduplicates client effect requests by logical key.
//
// This is a call-site guard, not a global change to SEffectManager: a mod calls
// FluxEffectGate.Allow("smoke.<entityId>", 250) before spawning. Visual output is
// unchanged when the key/cooldown is chosen to match the intended cadence. The
// key map is bounded so a long session cannot grow it without limit.
class FluxEffectGate
{
	protected static ref map<string,int> s_Last = new map<string,int>();
	protected static int s_MaxKeys = 4096;
	protected static int s_Allowed = 0;
	protected static int s_Blocked = 0;

	static bool Allow(string key, int cooldownMs)
	{
		if (!s_Last)
			s_Last = new map<string,int>();

		if (s_Last.Count() > s_MaxKeys)
		{
			s_Last.Clear();
			FluxCounters.Inc("effects.cache_reset");
		}

		int now = GetGame().GetTime();
		if (s_Last.Contains(key))
		{
			int last = s_Last.Get(key);
			if (now - last < cooldownMs)
			{
				s_Blocked++;
				FluxCounters.Inc("effects.blocked");
				return false;
			}
		}

		s_Last.Set(key, now);
		s_Allowed++;
		FluxCounters.Inc("effects.allowed");
		return true;
	}

	static void Forget(string key)
	{
		if (s_Last && s_Last.Contains(key))
			s_Last.Remove(key);
	}

	static void Reset()
	{
		if (s_Last)
			s_Last.Clear();
	}

	static int GetAllowed()
	{
		return s_Allowed;
	}

	static int GetBlocked()
	{
		return s_Blocked;
	}

	static int GetTrackedKeys()
	{
		if (!s_Last)
			return 0;
		return s_Last.Count();
	}
};
