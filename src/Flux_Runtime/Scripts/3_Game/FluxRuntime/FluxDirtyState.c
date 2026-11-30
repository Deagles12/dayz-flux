// Dirty-state helper for event-driven updates.
//
// A consumer marks a key when its inputs change and consumes the mark once per
// update. The map is per instance, not static, so it cannot grow unboundedly
// across missions.
class FluxDirtyState
{
	protected ref map<string,bool> m_Dirty = new map<string,bool>();

	void Mark(string key)
	{
		if (!m_Dirty)
			m_Dirty = new map<string,bool>();
		m_Dirty.Set(key, true);
	}

	void MarkAll()
	{
		if (!m_Dirty)
			m_Dirty = new map<string,bool>();
		m_Dirty.Set("__all", true);
	}

	bool IsDirty(string key)
	{
		if (!m_Dirty)
			return true;
		if (m_Dirty.Contains("__all"))
			return true;
		return m_Dirty.Contains(key);
	}

	bool Consume(string key)
	{
		if (!m_Dirty)
			return true;
		if (m_Dirty.Contains("__all"))
		{
			m_Dirty.Clear();
			return true;
		}
		if (m_Dirty.Contains(key))
		{
			m_Dirty.Remove(key);
			return true;
		}
		return false;
	}

	void Clear()
	{
		if (m_Dirty)
			m_Dirty.Clear();
	}
};
