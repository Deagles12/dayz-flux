// Frame-budget scheduler for background, non-critical work.
//
// It never touches input, physics, shooting, networking or mission-critical
// updates; only explicit FluxTask instances are executed. The per-frame budget
// prevents a queue from eating the frame.
class FluxFrameScheduler
{
	protected static ref array<ref FluxTask> s_Tasks = new array<ref FluxTask>();
	protected static int s_MaxTasksPerFrame = 4;
	protected static int s_BudgetMs = 2;

	static void Add(FluxTask task)
	{
		if (!task)
			return;
		if (!s_Tasks)
			s_Tasks = new array<ref FluxTask>();
		s_Tasks.Insert(task);
		FluxCounters.Inc("scheduler.queued");
	}

	static void SetBudget(int maxTasksPerFrame, int budgetMs)
	{
		s_MaxTasksPerFrame = Math.Max(1, maxTasksPerFrame);
		s_BudgetMs = Math.Max(0, budgetMs);
	}

	static void Tick(int nowMs, int maxTasks = 0)
	{
		if (!s_Tasks || s_Tasks.Count() == 0)
			return;
		if (maxTasks <= 0)
			maxTasks = s_MaxTasksPerFrame;

		int executed = 0;
		int started = GetGame().GetTime();
		for (int i = s_Tasks.Count() - 1; i >= 0; i--)
		{
			if (executed >= maxTasks)
				break;

			FluxTask task = s_Tasks.Get(i);
			if (!task)
			{
				s_Tasks.Remove(i);
				continue;
			}
			if (!task.IsDue(nowMs))
				continue;

			task.Execute();
			executed++;
			FluxCounters.Inc("scheduler.executed");

			if (task.IsDone())
				s_Tasks.Remove(i);

			if (GetGame().GetTime() - started >= s_BudgetMs)
			{
				FluxCounters.Inc("scheduler.budget_hit");
				break;
			}
		}
	}

	static int Count()
	{
		if (!s_Tasks)
			return 0;
		return s_Tasks.Count();
	}

	static void Clear()
	{
		if (s_Tasks)
			s_Tasks.Clear();
	}
};
