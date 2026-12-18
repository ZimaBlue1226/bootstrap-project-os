# Ground a new project

## Initialize a standalone local workspace

Only an explicit request to set up a new project starts this workflow. An audit, discussion, ordinary session start or document-only request does not. If the user opts out of Git, respect that scope.

1. Identify the intended root from the request. If the user asked to create a new directory, create only that directory in the intended location. Check the relevant instructions and existing sources. Use the actual project directory, never a parent containing unrelated projects.
2. From the skill directory run `python -X utf8 -B scripts/bootstrap_git.py --root <project-root> --init-project`. In a new standalone directory it initializes `main`, extends ignore rules and creates AGENTS.md if absent. Review project-specific ignores. Existing checkouts, enclosing repositories and worktrees are left untouched. The older `--init` flag is for Git-only setup.
3. Adapt the working agreements below. If the user opted out of Git, use the template directly and skip the Git steps. Preserve existing guidance. Keep confirmed scope and source links in the entry or link to their existing owners. Keep open work with its topic. Create no standing progress ledger.
4. For a fresh standalone project run `python -X utf8 -B scripts/validate_project_os.py --root <project-root> --new-project` and inspect `git -C <project-root> status --short --branch`. For an existing checkout or a Git opt-out, use ordinary route checks. Try the [discussion and handoff scenarios](validation-rubric.md#try-the-work). Report any remaining gaps.

The default stops before staging, committing, creating a remote or publishing. For an explicitly authorized first local commit, review the intended files, stage only named paths, inspect the staged diff, commit and verify the resulting tree. Keep remote actions separate.

## Adapt the working agreements

The [seed](../assets/templates/AGENTS.md.template) is a starting point. Replace generic text with the project's actual scope, source links and constraints that change decisions. Test a concrete task. Keep team-critical rules on evidence, ownership and publication available even on machines without a personal global file. Never copy personal preferences, a model or tool roster, project assumptions, credentials, private paths or approvals from another project.

For research, point to the agreed question, sample selection and actual report. Prefer the research skill when available. For design, name the source package, asset dependencies and review surface. For code, use existing build and test commands. Choose only applicable details. Keep the user's own vocabulary and language. Add background or an index only if sources justify a separate entry.

Use `_scratch/<task>/` on demand. Confirm the project ignores it. Never ignore deliverables or entire asset trees by default. Keep the chosen structure usable without temporary outputs. Preserve established alternatives and nested checkouts when repairing an existing workspace.

## Find the useful context

Start from what the user has supplied. Look for an existing source or person that can explain the decision at hand. If the purpose, audience, or access boundary matters and remains unclear, ask about that specific gap.

An exploratory project may have several candidate directions. Keep proposals and observations distinguishable from decisions. Record a next step when someone needs to resume it. A short discussion can finish without producing a handoff.

For a sparse workspace, use the supplied task or source first. Ask for an example only when the missing information affects setup. For an established project, try the same task with its current entry before adding anything. Follow external access rules and describe a missing source only if it affects the outcome.
