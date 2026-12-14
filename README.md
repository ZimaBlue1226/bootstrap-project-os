# bootstrap-project-os

[中文](README.zh.md) | [English](README.md)

A Codex skill for making projects resumable across agents and environments, and for simplifying existing project governance.

Start with a real task. Use the project's existing instructions, work in progress and responsible sources to find what a collaborator needs. Add guidance where a wrong starting point, lost handoff, or duplicated decision actually causes trouble.

## How it works

A small project might use one entry and a few links. An established team might keep its README, shared status document, source index, and trackers. Topic-specific handoffs and external systems are also supported. Keep useful conventions and record coordination details only where someone will use them. Requirements, design, implementation and observed behavior each establish different facts.

## Use

```text
Use $bootstrap-project-os to establish a project collaboration system using the sources already here.
```

```text
Use $bootstrap-project-os to audit this project. Report material problems without changing files.
```

```text
Use $bootstrap-project-os to refactor this older installation. Preserve useful facts and rationale, remove redundant maintenance, and verify cold start and update routing.
```

Bootstrap creates missing routes and gathers background when needed. An audit reports findings. A repair changes the affected sources within the requested scope.

A repair reads existing owners before writing. It restructures their current account, reconciles affected references, and retires redundant material only after checking consumers, unique information, authorization, and historical recovery. It does not apply another project's product rules, local paths, or release policy.

## Installation and updates

This private repository requires GitHub access. Its root is the skill package. For the established personal skill layout:

```bash
git clone https://github.com/ZimaBlue1226/bootstrap-project-os.git ~/.codex/skills/bootstrap-project-os
```

If the skill is already installed, inspect its remote, branch, local commits, and changes first. A clean checkout with no local commits can fetch and fast-forward the designated remote branch. Preserve and reconcile local improvements before updating a divergent installation.

Updating this skill does not migrate another project automatically. Invoke Repair in that project after obtaining the updated skill. [The migration guide](references/migration.md) explains how to preserve useful legacy content.

## Inspection and validation

Python 3.12 or later; standard library only.

```bash
python scripts/inspect_project.py --root <project-root>
python scripts/validate_project_os.py --root <project-root> --json
python -B -m unittest discover -s scripts/tests -v
```

The inspector reads metadata, skips sensitive and large-asset areas, and respects links and nested-repository boundaries. Use the target project's stricter exclusions when needed.

The validator tries `AGENTS.md`, `README.md`, then `CLAUDE.md`. Use `--route SOURCE` to select any document or section. Use `--route ENTRY INDEX DESTINATION` to check a chain. Legacy role maps still work. Use `--rendered FILE` for a newly filled package template. A project may keep a shared status document, context file or index as needed. [Validation guide](references/validation-rubric.md)

JSON reports retain `status`, `structure_status`, and `semantic_status: not_checked`. Exit codes are 0 for a valid checked scope, 1 for a structural issue, and 2 for invalid input. External sources are never fetched.

In a restricted environment, set the process's standard `TMP` and `TEMP` to a writable scratch directory before running tests. The tests create and clean isolated synthetic projects there.

## Package maintenance

`SKILL.md` is the agent entry. References contain conditional procedures; optional templates cover several common needs; scripts implement deterministic checks. The two READMEs describe the package for people.

Run regressions for changed behavior. Try representative work in isolation when an instruction changes what a collaborator will do. Include an established layout when compatibility is affected. Inspect the resulting decisions and artifacts.

Keep repository source, installed copies, and the remote distinct. Publish only with authorization, verify the resulting remote commit, and state which copies were updated.
