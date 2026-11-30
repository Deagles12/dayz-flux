// A schedulable unit of non-critical work. Execute() must be short and must
// never block; it is called from the mission frame with a small task budget.
class FluxTask
{
	protected int m_Priority = 0;
	protected int m_DueMs = 0;
	protected bool m_Done = false;

	void Setup(int priority, int delayMs)
	{
		m_Priority = priority;
		m_DueMs = GetGame().GetTime() + delayMs;
		m_Done = false;
	}

	int GetPriority()
	{
		return m_Priority;
	}

	bool IsDue(int nowMs)
	{
		return !m_Done && nowMs >= m_DueMs;
	}

	bool IsDone()
	{
		return m_Done;
	}

	void Complete()
	{
		m_Done = true;
	}

	// Override in a subclass. Kept empty so the base class compiles standalone.
	void Execute()
	{
		Complete();
	}
};
