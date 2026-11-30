# Next tasks

1. Restore exact source/build identity: make the vanilla source tree match the
   installed DayZ build (or extract the
   installed build's `scripts.pbo` and validate against that exact source).
2. Install/locate PresentMon and make the managed DayZDiag launcher available;
   capture vanilla, Flux-disabled, and one feature-enabled condition, five runs
   each, with raw CSVs and machine/game metadata.
3. Complete the 18 P0 and 54 P1 audit: read each owning class, trace callers,
   determine side and runtime frequency, verify Enforce Script interception,
   classify the finding, and record risk/test plan. Keep analyzer priority as a
   triage hint only.
4. Review the six addon trees from the actual candidate revision. The current
   checkout has uncommitted deletions for four of them; preserve this state
   until the owner confirms the intended revision boundary.
5. For any candidate with a measured baseline, implement one independently
   reversible, feature-flagged patch with a vanilla fallback; validate, boot,
   profile, A/B, and regression-test before acceptance.
6. Research renderer boundaries against confirmed 1.30 APIs. Prioritize
   evidence that normal Enforce Script cannot control engine-owned visibility,
   LOD, batching, streaming, frustum, or occlusion systems.
7. Commit only after reviewing and separating the existing worktree changes
   from the changes belonging to the current task.
