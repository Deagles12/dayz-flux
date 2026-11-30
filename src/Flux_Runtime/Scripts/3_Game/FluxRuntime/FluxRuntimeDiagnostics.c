// Diagnostics facade. All values come from counters and the cache that actually
// exist in this build; nothing is estimated.
class FluxRuntimeDiagnostics
{
	static void Dump()
	{
		string version;
		GetGame().GetVersion(version);
		Print("[Flux] engine version: " + version);
		Print("[Flux] " + FluxConfigCache.Stats());
		Print("[Flux] scheduler queued=" + string.Format("%1", FluxCounters.Get("scheduler.queued"))
			+ " executed=" + string.Format("%1", FluxCounters.Get("scheduler.executed"))
			+ " budget_hits=" + string.Format("%1", FluxCounters.Get("scheduler.budget_hit")));
		FluxRegistry.Dump();
		FluxCounters.Dump();
	}

	static string Summary()
	{
		return "modules=" + string.Format("%1", FluxRegistry.Count())
			+ " cache=" + string.Format("%1", FluxConfigCache.GetHitRate())
			+ " scheduler=" + string.Format("%1", FluxFrameScheduler.Count());
	}
};
