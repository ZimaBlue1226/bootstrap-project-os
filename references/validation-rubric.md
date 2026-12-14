# Validate the route used for the task

## Local checks

Run the read-only validator on the entry or routes affected by the change. Examples below use illustrative paths:

```bash
python scripts/validate_project_os.py --root .
python scripts/validate_project_os.py --root . --route 'guide.md#planning'
python scripts/validate_project_os.py --root . --route AGENTS.md guide.md 'docs/spec.md#scope'
python scripts/validate_project_os.py --root . --rendered AGENTS.md
```

With no options the script chooses the first existing entry in this order: `AGENTS.md`, `README.md`, `CLAUDE.md`. The report names the entry it checked. Use `--route PATH` when collaborators start elsewhere. A single source checks its outgoing local Markdown links, scoped to the specified heading and its subsections if supplied. A chain checks each named hop from the preceding document or section. Repeat `--route` to check separate routes. The script never fetches external links. For assets and directories it checks existence and leaves any fragment to their renderer.

The validator supports relative inline Markdown links and reference links, UTF-8 paths, and ordinary Markdown heading fragments. Use the actual renderer for other markup or renderer-specific anchors. Inline examples, code fences and comments do not declare routes. A route check does not recursively audit the project. The reported scope and `semantic_status: not_checked` distinguish structural results from a working handoff.

In an outgoing-link check, an explicit marker immediately after a link such as `[preview](preview.html)（如存在）` or `[preview](preview.html) (optional)` makes an absent destination a review item. Invalid paths, bad headings in existing files, declared owners and explicitly selected route hops still fail.

An entry check still validates previous `project-os:role-map` declarations, including shared owners and external owners. Only explicitly mapped owners or existing legacy entries referenced in the entry participate. A missing declared owner is an error. A selected chain follows visible Markdown links. Legacy grounding markers report what the context owner declared.

Use `--rendered FILE` on outputs of this skill's templates to check for the package's own unfilled tokens. Existing documents may contain prompt variables and work-in-progress examples.

Local reads stay within the project and respect credentials, links, junctions, and independent repository boundaries. Report unavailable external sources when access matters to the task.

## Try the work

Start at the same place as a collaborator with no chat history. Use a representative request. Look at what they read, what they used as authority, and what they produced or changed. Someone who already has the relevant artifact can start there. The appropriate result can be a discussion, an updated artifact, or a handoff.

For a change to the skill, run script regressions and an independent behavior trial when delegation is available and authorized. Give the evaluator the request, skill and minimum raw artifacts without the expected solution. Keep the trial isolated from real edits and external actions. Include an established layout when a change affects compatibility. Stop when the affected paths work and no material issue remains.
