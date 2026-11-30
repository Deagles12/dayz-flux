// Base contract for a Flux feature module.
//
// No constructors with parameters are used: subclasses override GetName() and
// the registry calls OnInit(). This keeps modded-class composition predictable.
class FluxModule
{
	protected bool m_Enabled = true;
	protected bool m_Initialized = false;
	protected int m_FrameCount = 0;

	string GetName()
	{
		return "flux.module";
	}

	string GetVersion()
	{
		return FluxVersion.Get();
	}

	bool IsEnabled()
	{
		return m_Enabled;
	}

	void SetEnabled(bool enabled)
	{
		m_Enabled = enabled;
	}

	bool IsInitialized()
	{
		return m_Initialized;
	}

	int GetFrameCount()
	{
		return m_FrameCount;
	}

	// Return false to signal a controlled failure; the module stays disabled.
	bool OnInit()
	{
		m_Initialized = true;
		return true;
	}

	void OnShutdown()
	{
		m_Initialized = false;
	}

	void OnFrame(float timeslice)
	{
		m_FrameCount++;
	}
};
