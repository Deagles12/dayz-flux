// EXPERIMENT FLX-R010-1bdc80
//
// Vanilla NotificationUI.Update() performs five FindAnyWidget() tree walks for
// every fading notification, every frame (3_game/client/notifications/notificationui.c:203-207).
// This override resolves those children once per notification root and reuses
// them until the root is deleted.
//
// Behaviour is identical: same widgets, same alpha math, same delete ordering.
// The feature flag falls back to super.Update() so the vanilla path is intact.
//
// Risk: Update() is copied. If Bohemia changes the fade logic in a later build,
// this copy must be re-diffed. The analyzer/validator gate catches API drift.

class FluxNotificationWidgetSet
{
	ref Widget TopSpacer;
	ref Widget BottomSpacer;
	ref Widget Title;
	ref Widget Detail;
	ref Widget Name;
	bool Resolved = false;
};

modded class NotificationUI
{
	protected ref map<Widget, ref FluxNotificationWidgetSet> m_FluxChildCache;

	// Bound the cache: notifications are transient, and a stale entry must never
	// become unbounded state in a long session.
	protected static int FLUX_NOTIFICATION_CACHE_LIMIT = 128;

	protected FluxNotificationWidgetSet FluxResolveChildren(Widget root)
	{
		if (!m_FluxChildCache)
			m_FluxChildCache = new map<Widget, ref FluxNotificationWidgetSet>();

		if (m_FluxChildCache.Contains(root))
		{
			FluxNotificationWidgetSet existing = m_FluxChildCache.Get(root);
			if (existing && existing.Resolved)
			{
				FluxCounters.Inc("ui.notification.hit");
				return existing;
			}
		}

		if (m_FluxChildCache.Count() > FLUX_NOTIFICATION_CACHE_LIMIT)
		{
			m_FluxChildCache.Clear();
			FluxCounters.Inc("ui.notification.cache_reset");
		}

		FluxNotificationWidgetSet resolved = new FluxNotificationWidgetSet();
		resolved.TopSpacer = root.FindAnyWidget("TopSpacer");
		resolved.BottomSpacer = root.FindAnyWidget("BottomSpacer");
		resolved.Title = root.FindAnyWidget("Title");
		resolved.Detail = root.FindAnyWidget("Detail");
		resolved.Name = root.FindAnyWidget("Name");
		resolved.Resolved = true;
		m_FluxChildCache.Set(root, resolved);
		FluxCounters.Inc("ui.notification.miss");
		return resolved;
	}

	override void Update(float timeslice)
	{
		if (!FluxFeatureFlags.IsEnabled("ui.notification_cache"))
		{
			super.Update(timeslice);
			return;
		}

		UpdateOffset();

		float x;
		m_Spacer.GetScreenSize(x, m_TargetHeight);
		bool is_near = (m_CurrentHeight + 0.01 < m_TargetHeight || m_CurrentHeight - 0.01 > m_TargetHeight);
		if (is_near)
		{
			m_CurrentHeight = Math.SmoothCD(m_CurrentHeight, m_TargetHeight, m_VelArr, 0.2, 10000, timeslice);
			m_Root.SetSize(m_Width, m_CurrentHeight);
		}
		else if (m_TargetHeight != m_CurrentHeight)
		{
			m_CurrentHeight = m_TargetHeight;
			m_Root.SetSize(m_Width, m_CurrentHeight);
			m_VelArr[0] = 0;
		}

		for (int i = 0; i < m_WidgetTimers.Count(); )
		{
			Widget w = m_WidgetTimers.GetElement(i);
			float new_alpha = Math.Clamp(w.GetAlpha() - timeslice / NotificationSystem.NOTIFICATION_FADE_TIME, 0, 1);
			if (new_alpha > 0)
			{
				w.SetAlpha(new_alpha);

				FluxNotificationWidgetSet widgets = FluxResolveChildren(w);
				Widget w_c = widgets.TopSpacer;
				Widget w_c2 = widgets.BottomSpacer;
				Widget w_c3 = widgets.Title;
				Widget w_c4 = widgets.Detail;
				Widget w_c5 = widgets.Name;

				if (w_c && w_c2)
				{
					float new_alpha_cont = Math.Clamp(w_c.GetAlpha() - timeslice / NotificationSystem.NOTIFICATION_FADE_TIME, 0, 1);
					w_c.SetAlpha(new_alpha_cont);
					w_c2.SetAlpha(new_alpha_cont);
					w_c3.SetAlpha(new_alpha_cont);
					w_c4.SetAlpha(new_alpha_cont);
				}
				if (w_c5)
				{
					float new_alpha_voice = Math.Clamp(w_c5.GetAlpha() - timeslice / NotificationSystem.NOTIFICATION_FADE_TIME, 0, 1);
					w_c5.SetAlpha(new_alpha_voice);
				}
				i++;
			}
			else
			{
				if (m_FluxChildCache)
					m_FluxChildCache.Remove(w);
				delete w;
				m_WidgetTimers.RemoveElement(i);
				UpdateTargetHeight();
			}
		}
	}
};
