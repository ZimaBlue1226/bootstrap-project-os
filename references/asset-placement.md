# Placement and lifecycle

Use the project's coherent existing layout. Physical location helps retrieval but does not confer authority; a draft in `docs/` remains a draft if that is its declared state.

## Task scratch

Use ignored `_scratch/<task>/` for disposable intermediate files in a new project. Do not create it until needed. Keep final assets, reusable tooling and required evidence outside scratch. Check outgoing references and needed inputs before calling a task folder disposable. Other tasks can still be active. Do not automatically delete anything. Treat existing alternate layouts, nested repositories, worktrees and sole copies separately.

## Choosing a location

Put a draft where its next editor will look. A feature folder, a design tool or the existing issue may already hold its context. Keep maintained instructions with the people or tools that use them. Group files when different owners, access requirements or delivery methods call for it.

For assets, follow the team's versioning, licensing, delivery and storage conventions. If a file is local to one device, give the next editor the location and transfer details they need.

## Existing material

For each affected item, decide whether to keep it, consolidate it into an existing owner, relocate it, register an external owner, or retire it. Preview material moves and uncertain ownership changes. Continue within the user's existing authorization.

Before retiring or moving content, verify its current use, inbound references, tool dependencies, unique information, and historical recoverability. Never infer disposability from an extension or absence from the index. Untracked content is not recoverable merely because the project uses Git.

Update affected references after moves. Register only sources and assets that another collaborator needs to find; ephemeral outputs do not require index entries or a cleanup ledger.

## History and archives

Use version history for old committed copies. Do not create an archive directory or an archive-boundary document by default. Preserve an established archive when it contains useful unique evidence or serves a real retention need. Mark that boundary in the existing source index or archive entry and keep it out of ordinary cold start.

Completion alone does not determine disposal. A completed report can remain useful evidence, while a failed temporary export may have no continuing purpose. Preserve useful background in its existing or appropriate local source with a clear reference status.

## Access and cleanup

Link to the responsible external source and note access details when they matter. Record sensitive locations without reading their content. Inspect a large asset when the task requires it, using the path supplied by the user or the responsible source.

Before recursive cleanup, resolve explicit absolute targets inside the intended workspace, reject links and junctions, and inspect the selected subtree for independent repositories and protected content. Use one filesystem mechanism, process only known paths, and avoid extension-wide deletion. Keep needed uncommitted work before cleanup.

Document a placement convention where people need it if the convention is hard to infer. Register assets or sources that a collaborator would otherwise have trouble finding.
