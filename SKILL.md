---
name: bootstrap-project-os
description: Use for project onboarding setup, collaboration audits, or repairing broken handoffs and shared instructions. Ordinary product discussions, source lookups, design and content work use the project’s own guidance directly.
---

# Bootstrap Project OS

Start with a task a collaborator actually needs to do. Find where they would start, which source answers their question, and what they might get wrong without project-specific guidance. A small project may already have everything it needs.

## Choose the change

- For a **bootstrap**, reuse working conventions and add the missing directions. [Onboarding](references/onboarding-protocol.md) covers projects with little evidence.
- For an **audit**, inspect the routes and report concrete problems. Leave the project untouched.
- For a **repair**, update the sources and references affected by the request. Use [migration](references/migration.md) before retiring material with possible readers or unique content.

Read the applicable agent instructions and follow a task from its actual starting point. That may be a source the user supplied, an existing entry, a tracker record, or a draft. Consult project background when it affects the judgment. If the user is exploring a question, the outcome can remain open. Respect discussion-only requests.

When sources are hard to locate, `scripts/inspect_project.py --root <project-root>` can inventory names without reading contents. Respect the project's access and directory boundaries. Use [collaboration](references/collaboration.md) when a repository change, concurrent work, publication, or a version claim depends on the baseline.

## Decide what belongs where

Keep the project-specific instruction that would change a collaborator's action. An entry can point to an existing index or to the relevant section of a source. A task-local note makes sense if the next person needs a fact the deliverable cannot show. A shared status document works when people already use it to coordinate across tasks.

[The governance model](references/governance-model.md) distinguishes intended behavior, adopted decisions, implementation, and observations. Update the source that owns the change. Preserve the rationale or evidence that affects the next decision. Link to an external owner when that is where the team works.

Use the [templates](assets/templates/) individually if they save work. Choose the filename, location and sections that serve this project. For placement or safe cleanup, see [asset placement](references/asset-placement.md). Keep examples from previous projects out of general rules unless the user adopts them.

## Check the result

Try the affected task from the entry the next collaborator will actually receive. Can they reach the right source, respect its authority, and produce the requested outcome without unrelated reads or writes?

Compare the actual instructions at both ends of a handoff. Check for conflicting authority or prerequisites. Keep optional material separate from blockers for this task. A link check cannot tell whether an instruction is current, a decision is approved, or a release is live.

Use `scripts/validate_project_os.py --root <project-root>` for a conventional local entry. For a different entry, use `--route PATH`. A route can also name a section or trace several links through an index. Use `--rendered FILE` for an output you filled from a supplied template. Report what you tried and where any unpublished work lives. [Validation guide](references/validation-rubric.md)
