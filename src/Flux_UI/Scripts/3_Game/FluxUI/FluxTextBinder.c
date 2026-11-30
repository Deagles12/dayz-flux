// Applies text only when it differs from the last value this binder wrote.
//
// This is deliberately instance-scoped: it does not cache by widget name and
// cannot serve a stale widget after a layout rebuild. Re-bind after rebuilding.
class FluxTextBinder
{
	protected Widget m_Widget;
	protected string m_Last;
	protected bool m_HasValue = false;
	protected int m_Applied = 0;
	protected int m_Skipped = 0;

	void Bind(Widget widget)
	{
		m_Widget = widget;
		m_HasValue = false;
	}

	Widget GetWidget()
	{
		return m_Widget;
	}

	bool Set(string text)
	{
		if (!m_Widget)
			return false;

		if (m_HasValue && m_Last == text)
		{
			m_Skipped++;
			FluxCounters.Inc("ui.text.skipped");
			return false;
		}

		m_Widget.SetText(text);
		m_Last = text;
		m_HasValue = true;
		m_Applied++;
		FluxCounters.Inc("ui.text.applied");
		return true;
	}

	bool SetVisible(bool visible)
	{
		if (!m_Widget)
			return false;
		if (m_Widget.IsVisible() == visible)
		{
			FluxCounters.Inc("ui.visible.skipped");
			return false;
		}
		m_Widget.Show(visible);
		FluxCounters.Inc("ui.visible.applied");
		return true;
	}

	int GetApplied()
	{
		return m_Applied;
	}

	int GetSkipped()
	{
		return m_Skipped;
	}
};
