// Applies a colour only when it differs from the last applied value.
class FluxColorBinder
{
	protected Widget m_Widget;
	protected int m_Last = 0;
	protected bool m_HasValue = false;

	void Bind(Widget widget)
	{
		m_Widget = widget;
		m_HasValue = false;
	}

	bool Set(int color)
	{
		if (!m_Widget)
			return false;
		if (m_HasValue && m_Last == color)
		{
			FluxCounters.Inc("ui.color.skipped");
			return false;
		}
		m_Widget.SetColor(color);
		m_Last = color;
		m_HasValue = true;
		FluxCounters.Inc("ui.color.applied");
		return true;
	}

	int GetLast()
	{
		return m_Last;
	}
};
