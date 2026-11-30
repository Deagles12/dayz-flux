// Module registry with duplicate protection and fault containment at the
// module boundary. A module that returns false from OnInit is disabled and the
// remaining modules continue to run.
class FluxRegistry
{
	protected static ref array<ref FluxModule> s_Modules = new array<ref FluxModule>();

	static FluxModule Find(string name)
	{
		if (!s_Modules)
			return null;
		foreach (FluxModule module : s_Modules)
		{
			if (module && module.GetName() == name)
				return module;
		}
		return null;
	}

	static bool Register(FluxModule module)
	{
		if (!module)
			return false;
		if (!s_Modules)
			s_Modules = new array<ref FluxModule>();
		if (Find(module.GetName()))
		{
			FluxLog.Warn("duplicate module ignored: " + module.GetName());
			return false;
		}

		s_Modules.Insert(module);

		bool allowed = FluxConfig.Get().Enabled
			&& !FluxSafeMode.IsEnabled()
			&& FluxFeatureFlags.IsEnabled(module.GetName());

		if (!allowed)
		{
			module.SetEnabled(false);
			FluxLog.Info("module disabled: " + module.GetName());
			return true;
		}

		if (!module.OnInit())
		{
			module.SetEnabled(false);
			FluxLog.Warn("module OnInit failed, disabled: " + module.GetName());
			return false;
		}

		FluxLog.Debug("module ready: " + module.GetName());
		return true;
	}

	static void TickAll(float timeslice)
	{
		if (!s_Modules)
			return;
		foreach (FluxModule module : s_Modules)
		{
			if (module && module.IsEnabled() && module.IsInitialized())
				module.OnFrame(timeslice);
		}
	}

	static void ShutdownAll()
	{
		if (!s_Modules)
			return;
		foreach (FluxModule module : s_Modules)
		{
			if (module)
				module.OnShutdown();
		}
		s_Modules.Clear();
	}

	static int Count()
	{
		if (!s_Modules)
			return 0;
		return s_Modules.Count();
	}

	static void Dump()
	{
		if (!s_Modules)
			return;
		Print("[Flux] modules: " + string.Format("%1", s_Modules.Count()));
		foreach (FluxModule module : s_Modules)
		{
			if (module)
			{
				Print("[Flux]   " + module.GetName()
					+ " enabled=" + string.Format("%1", module.IsEnabled())
					+ " frames=" + string.Format("%1", module.GetFrameCount()));
			}
		}
	}
};
