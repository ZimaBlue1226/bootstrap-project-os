# Execution environments and agent coordination

## Establish the working baseline

Use this guidance when the task depends on a working copy or shared version. For a repository, use its actual remote and collaboration policy. For a hosted document or design file, establish which version and editing surface the collaborators use.

Check the checkout when preparing shared edits or integration, resuming unpublished work, or making a claim about a repository version. Inspect the relevant branch and local changes. Fetch when the task needs the remote baseline and project policy and access allow it. A discussion based on supplied material can proceed directly.

For a clean checkout on the designated branch, compare it with its remote counterpart. A fast-forward can update an exclusively behind checkout when the project permits it. Reread changed sources afterward.

Preserve dirty worktrees and local commits. Determine ownership before integrating. Avoid automatically stashing, resetting, discarding, or force-pushing. Continue the original task on its existing baseline when appropriate. An isolated worktree is useful when unrelated edits would otherwise mix.

If fetching fails, state the current branch and known commit without claiming synchronization. Continue safe reads. Follow the user's or project's offline-edit policy; network failure does not silently authorize divergent writes.

## Coordinate by ownership

Coordinate when concurrent edits could overwrite one another. In code, separate branches or worktrees may be appropriate. For a shared asset, the team might divide ownership, use the tool's collaboration features or take turns saving. Follow the conventions of the surface being edited.

Delegation is conditional on the task and available authorization, not a standing instruction to spawn agents. When used, give each agent the concrete outcome, source references, baseline, allowed files or systems, validation expectation, and limits on external actions. Give an independent evaluator raw inputs and a realistic request without the intended answer or suspected defect.

The coordinator integrates outcomes, checks conflicts and combined behavior, and records any remaining dependency with the affected task. Subagent completion does not itself mean integration, acceptance, or release. Avoid concurrent edits to the same document.

## Publish and hand off

Apply authorization to the named operation, destination and content. For a website, document or message, verify the result at that destination. Publication through those channels never grants permission to commit, merge or push Git changes.

Only for an explicitly authorized Git push, verify the intended branch, changes and tests, refresh the remote baseline and compare it with the intended commit. If reconciliation requires an unauthorized operation, pause that step. Push normally within scope and verify the resulting remote commit. Inspect rejections without forcing a push.

Report where unsynchronized work remains. Git does not transport untracked or ignored assets, installed tools, credentials, or access rights. A successful local test does not establish a second environment's readiness.

Skill maintenance may involve a source repository, an installed copy, and distribution on the remote. Compare their commits and content before updating; preserve local improvements. State which copies were updated rather than calling all of them "latest" without verification.
