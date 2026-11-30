// Caches widget references for one layout root.
//
// Invalidate() is mandatory after the layout is rebuilt or the menu is
// destroyed: widgets are engine-owned objects and a stale reference is a bug,
// not a micro-optimization. Cached lookups are counted so the hit rate can be
// measured in-game.
class FluxWidgetCache
{
	protected Widget m_Root;
	protected ref map<string, Widget> m_Widgets = new map<string, Widget>();

	void Bind(Widget root)
	{
		m_Root = root;
		Invalidate();
	}

	Widget Get(string name)
	{
		if (!m_Root)
			return null;
		if (!m_Widgets)
			m_Widgets = new map<string, Widget>();

		if (m_Widgets.Contains(name))
		{
			Widget cached = m_Widgets.Get(name);
			if (cached)
			{
				FluxCounters.Inc("ui.widget.hit");
				return cached;
			}
			m_Widgets.Remove(name);
		}

		Widget found = m_Root.FindAnyWidget(name);
		if (found)
			m_Widgets.Set(name, found);
		FluxCounters.Inc("ui.widget.miss");
		return found;
	}

	void Invalidate()
	{
		if (m_Widgets)
			m_Widgets.Clear();
		FluxCounters.Inc("ui.widget.invalidated");
	}

	int Count()
	{
		if (!m_Widgets)
			return 0;
		return m_Widgets.Count();
	}
};
