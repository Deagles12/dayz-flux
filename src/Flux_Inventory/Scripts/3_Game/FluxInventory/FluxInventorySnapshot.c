// A shallow inventory snapshot: classname -> count. Used to decide whether the
// inventory UI needs a rebuild at all, instead of recreating widgets every
// refresh. It intentionally does not hold item references, so it cannot keep
// entities alive.
class FluxInventorySnapshot
{
	protected ref map<string,int> m_Counts = new map<string,int>();
	protected int m_Total = 0;

	void Clear()
	{
		if (!m_Counts)
			m_Counts = new map<string,int>();
		m_Counts.Clear();
		m_Total = 0;
	}

	// EnumerateInventory is the vanilla traversal (see 4_world/entities/itembase.c:1227).
	void Capture(EntityAI root)
	{
		Clear();
		if (!root)
			return;

		GameInventory inventory = root.GetInventory();
		if (!inventory)
			return;

		ref array<EntityAI> items = new array<EntityAI>();
		inventory.EnumerateInventory(InventoryTraversalType.PREORDER, items);

		for (int i = 0; i < items.Count(); i++)
		{
			EntityAI item = items.Get(i);
			if (!item)
				continue;
			string type = item.GetType();
			int count = m_Counts.Get(type);
			m_Counts.Set(type, count + 1);
			m_Total++;
		}

		FluxCounters.Inc("inventory.snapshot");
	}

	int Total()
	{
		return m_Total;
	}

	int GetCount(string type)
	{
		if (!m_Counts)
			return 0;
		return m_Counts.Get(type);
	}

	bool Differs(FluxInventorySnapshot other)
	{
		if (!other)
			return true;
		if (m_Total != other.Total())
			return true;
		if (m_Counts.Count() != other.m_Counts.Count())
			return true;

		foreach (string type, int count : m_Counts)
		{
			if (other.GetCount(type) != count)
				return true;
		}
		return false;
	}

	// Types whose count changed, for targeted UI updates.
	array<string> ChangedTypes(FluxInventorySnapshot other)
	{
		ref array<string> changed = new array<string>();
		if (!other)
			return changed;

		foreach (string type, int count : m_Counts)
		{
			if (other.GetCount(type) != count)
				changed.Insert(type);
		}
		foreach (string type2, int count2 : other.m_Counts)
		{
			if (GetCount(type2) != count2 && changed.Find(type2) < 0)
				changed.Insert(type2);
		}
		return changed;
	}
};
