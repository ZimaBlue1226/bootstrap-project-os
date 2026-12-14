"""Script behavior regressions. Agent trials are a separate validation step."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from inspect_project import inspect
from validate_project_os import CORE_FILES, resolve_roles, validate


class ProjectOSTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="project-os-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def seed(self, mapping=None):
        owners = {**CORE_FILES, **(mapping or {})}
        texts = {
            "collaboration_rules": "Read project sources before changes.\n" + "\n".join(owners.values()),
            "stable_context": "Atlas helps local walkers find maintained trails. No booking or payment.",
            "current_work": "Pilot released by user confirmation. Next: review feedback.",
            "artifact_navigation": "docs owns specifications; work owns drafts. History is in Git.",
            "durable_decisions": "An existing ADR process owns architecture rationale.",
            "effective_history": "Public release notes are used by the packaging tool.",
        }
        if mapping is not None:
            texts["collaboration_rules"] += "\n<!-- project-os:role-map=" + json.dumps(mapping) + " -->"
        merged = {}
        for role, name in owners.items():
            if not name.startswith(("https://", "http://")):
                merged[name] = merged.get(name, "") + texts[role] + "\n"
        for name, content in merged.items():
            self.put(name, content)

    def codes(self, report):
        return {item["code"] for item in report["issues"]}

    def test_four_owners_without_markers_or_logs(self):
        self.seed()
        result = validate(self.root)
        self.assertEqual(result["status"], "valid")
        self.assertEqual(result["semantic_status"], "not_checked")
        self.assertEqual(result["issues"], [])
        self.assertEqual(set(p.name for p in self.root.iterdir()),
                         {"AGENTS.md", "project_context.md", "current_work.md", "artifact_index.md"})

    def test_absent_optional_link_is_review_only_and_local_to_one_link(self):
        self.put("README.md", "[preview](preview.html)（如存在） [real](mix.wav)\n"
                             "[other][p] (optional)\n[p]: other.html\n")
        result = validate(self.root)
        self.assertEqual(result["errors"], 1)
        self.assertEqual({i["path"] for i in result["issues"] if i["severity"] == "review"},
                         {"preview.html", "other.html"})
        self.assertEqual(result["checked_local_links"], 3)
        self.assertEqual(validate(self.root, [["README.md", "preview.html"]])["errors"], 1)

    def test_optional_marker_cannot_hide_bad_fragment_or_unsafe_route(self):
        self.put("README.md", "[one](guide.md#gone) (optional) [two](../out.md)（如存在）")
        self.put("guide.md", "# Intro")
        self.assertEqual(self.codes(validate(self.root)), {"invalid-document", "unsafe-route"})

    def test_no_self_reference_required(self):
        self.seed()
        path = self.root / "AGENTS.md"
        path.write_text(path.read_text(encoding="utf-8").replace("AGENTS.md", "this entry"), encoding="utf-8")
        self.assertEqual(validate(self.root)["status"], "valid")

    def test_inspection_and_validation_never_mutate(self):
        self.seed()
        self.put("docs/spec.md", "existing domain material")
        before = {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        inspect(self.root, 3)
        validate(self.root)
        after = {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_templates_can_be_used_independently(self):
        templates = Path(__file__).resolve().parents[2] / "assets/templates"
        values = {
            "PROJECT_NAME": "Atlas",
            "PROJECT_SPECIFIC_PURPOSE_OR_SCOPE": "An offline walking guide.",
            "WHEN_TO_USE_WHICH_EXISTING_SOURCE": "Use [trail notes](trails.md) to plan a walk.",
            "WORKING_AGREEMENTS_THAT_AFFECT_ACTION": "Check path closures before publishing.",
            "PROJECT_PURPOSE_USERS_AND_SCOPE": "Helps walkers plan short trips.",
            "STABLE_PRINCIPLES_WITH_RELEVANT_RATIONALE": "Offline lookup is needed on the route.",
            "HANDOFF_SCOPE": "River trail repairs",
            "WHAT_THE_NEXT_COLLABORATOR_NEEDS": "The temporary bridge closes on Monday.",
            "LINK_TO_THE_WORK_IN_PROGRESS": "[Trail notes](trails.md)",
            "TASK_OR_QUESTION": "Plan a walk",
            "LINK_TO_RESPONSIBLE_SOURCE": "[Trail notes](trails.md)",
        }
        self.put("trails.md", "River trail")
        for template in templates.glob("*.template"):
            output = template.name.removesuffix(".template")
            body = template.read_text(encoding="utf-8")
            self.put(output, body)
            self.assertIn("unresolved-placeholder", self.codes(validate(self.root, rendered=[output])))
            for key, value in values.items():
                body = body.replace("{{" + key + "}}", value)
            self.put(output, body)
            self.assertEqual(validate(self.root, [[output]], [output])["issues"], [])
            (self.root / output).unlink()

    def test_reuse_existing_readme_status_and_adr(self):
        self.seed({"stable_context": "README.md", "current_work": "STATUS.md",
                   "durable_decisions": "docs/adr-index.md"})
        self.put("src/app.txt", "user work")
        self.assertEqual(validate(self.root)["status"], "valid")
        self.assertFalse((self.root / "project_context.md").exists())
        self.assertFalse((self.root / "current_work.md").exists())
        self.assertFalse((self.root / "decision_log.md").exists())
        self.assertEqual((self.root / "src/app.txt").read_text(), "user work")

    def test_shared_owner(self):
        self.seed({"stable_context": "README.md", "current_work": "README.md"})
        self.assertEqual(validate(self.root)["status"], "valid")

    def test_purposeful_history_is_optional_but_supported(self):
        self.seed({"effective_history": "RELEASE_NOTES.md"})
        self.assertEqual(validate(self.root)["status"], "valid")
        (self.root / "RELEASE_NOTES.md").unlink()
        self.assertIn("missing-core-role", self.codes(validate(self.root)))

    def test_unmapped_legacy_logs_are_not_read(self):
        self.seed()
        self.put("changelog.md", "{{unrelated template example}}")
        self.put("decision_log.md", "old content")
        original = Path.read_text
        def guarded(path, *args, **kwargs):
            self.assertNotIn(path.name, {"changelog.md", "decision_log.md"})
            return original(path, *args, **kwargs)
        with patch.object(Path, "read_text", guarded):
            self.assertEqual(validate(self.root)["status"], "valid")
        self.assertTrue((self.root / "changelog.md").exists())

    def test_external_owner_is_a_review_item_not_a_local_copy(self):
        self.seed({"current_work": "https://example.invalid/board"})
        result = validate(self.root)
        self.assertEqual(result["status"], "valid")
        self.assertEqual(result["external_roles"], ["current_work"])
        self.assertIn("external-role-unverified", self.codes(result))
        self.assertEqual(result["semantic_status"], "not_checked")
        self.assertFalse((self.root / "current_work.md").exists())

    def test_declared_gap_is_not_a_structural_failure(self):
        self.seed()
        self.put("project_context.md", "Atlas purpose known; current source ownership needs input.\n"
                 "<!-- project-os:grounding-status=needs-input -->")
        result = validate(self.root)
        self.assertEqual(result["status"], "valid")
        self.assertIn("declared-context-gap", self.codes(result))

    def test_ready_marker_cannot_certify_semantics(self):
        self.seed()
        self.put("project_context.md", "Atlas.\n<!-- project-os:grounding-status=ready -->")
        self.assertEqual(validate(self.root)["semantic_status"], "not_checked")

    def test_malformed_or_conflicting_grounding_declaration(self):
        self.seed()
        for value in ("unknown", "ready -->\n<!-- project-os:grounding-status=needs-input"):
            self.put("project_context.md", "<!-- project-os:grounding-status=" + value + " -->")
            self.assertIn("invalid-grounding-marker", self.codes(validate(self.root)))
        self.put("project_context.md", "<!-- project-os:grounding-status=ready")
        self.assertEqual(validate(self.root)["status"], "invalid")

    def test_no_global_roles_or_index_required(self):
        self.put("AGENTS.md", "This is a single-file project.")
        self.assertEqual(validate(self.root)["issues"], [])
        self.put("README.md", "Legacy notes can stay here.")
        self.put("AGENTS.md", "The former current_work.md was retired. See [notes](README.md).")
        self.assertEqual(validate(self.root)["role_sources"], {"collaboration_rules": "AGENTS.md"})

    def test_use_an_existing_entry_without_creating_another(self):
        self.put("CLAUDE.md", "Discuss the supplied idea.")
        self.assertEqual(validate(self.root)["routes"], [["CLAUDE.md"]])
        self.put("README.md", "Start with the [draft](topic.md).")
        self.put("topic.md", "Ideas under discussion.")
        self.assertEqual(validate(self.root)["routes"], [["README.md"]])
        self.assertEqual(validate(self.root)["checked_local_links"], 1)
        self.put("AGENTS.md", "Use the entry for the task.")
        self.assertEqual(validate(self.root)["routes"], [["AGENTS.md"]])
        self.assertEqual(validate(self.root, [["README.md"]])["checked_local_links"], 1)

    def test_custom_named_entry_or_misplaced_directory(self):
        self.put("START.md", "Choose the appropriate source.")
        self.assertIn("entry-not-selected", self.codes(validate(self.root)))
        self.assertEqual(validate(self.root, [["START.md"]])["issues"], [])
        (self.root / "AGENTS.md").mkdir()
        self.assertTrue(validate(self.root)["errors"])
        self.assertTrue(validate(self.root, rendered=["AGENTS.md"])["errors"])

    def test_follow_the_reachable_section_when_two_links_share_a_file(self):
        self.put("README.md", "[team](index.md#people) and [work](index.md#topics)")
        self.put("index.md", "# People\nOther collaborators.\n# Topics\n[brief](brief.md)\n"
                 "# Old\n[retired](outdated.md)")
        self.put("brief.md", "Current brief.")
        chain = ["README.md", "index.md", "brief.md"]
        self.assertEqual(validate(self.root, [chain])["issues"], [])
        self.assertIn("unreachable-hop", self.codes(validate(self.root, [[*chain[:2], "outdated.md"]])))
        self.put("README.md", "[old](index.md#gone) and [work](index.md#topics)")
        self.assertEqual(validate(self.root, [chain])["issues"], [])
        self.assertTrue(validate(self.root)["errors"])  # A full check of README still catches its broken link.

    def test_legacy_bindings_still_work_and_are_distinct_from_clickable_routes(self):
        self.seed()
        self.put("artifact_index.md", "[draft](draft.md)")
        self.put("draft.md", "Unfinished topic.")
        self.assertEqual(validate(self.root)["issues"], [])
        route = [["AGENTS.md", "artifact_index.md", "draft.md"]]
        self.assertIn("unreachable-hop", self.codes(validate(self.root, route)))
        self.put("AGENTS.md", "See [the index](artifact_index.md).")
        self.assertEqual(validate(self.root, route)["issues"], [])
        self.put("AGENTS.md", '<!-- project-os:role-map={\n    "stable_context": "draft.md"\n} -->')
        self.assertEqual(validate(self.root)["role_sources"]["stable_context"], "draft.md")
        self.assertIn("unreachable-hop", self.codes(validate(self.root, [["AGENTS.md", "draft.md"]])))

    def test_missing_declared_file_or_mapped_owner(self):
        self.put("AGENTS.md", "See [guide](guide.md).")
        self.assertIn("missing-target", self.codes(validate(self.root)))
        self.put("AGENTS.md", '<!-- project-os:role-map={"stable_context":"elsewhere.md"} -->')
        self.assertIn("missing-core-role", self.codes(validate(self.root)))

    def test_scoped_multihop_and_missing_section_or_destination(self):
        self.put("AGENTS.md", "Start at [index](docs/index.md).")
        self.put("docs/index.md", "# Research\n[other](missing.md)\n# Sketches\n[board][board]\n"
                 "# More\n[board]: ../design/guide%20v2.md#草图\n")
        self.put("design/guide v2.md", "# 草图\nUse the current board.")
        chain = ["AGENTS.md", "docs/index.md#sketches", "design/guide v2.md#草图"]
        self.assertEqual(validate(self.root, [chain])["checked_local_links"], 2)
        self.assertEqual(validate(self.root, [chain, ["docs/index.md#sketches"]])["issues"], [])
        self.assertIn("missing-target", self.codes(validate(self.root, [["docs/index.md"]])))
        self.assertIn("unreachable-hop", self.codes(validate(self.root, [["AGENTS.md", chain[-1]]])))
        self.put("design/guide v2.md", "# Other heading")
        self.assertTrue(validate(self.root, [chain])["errors"])
        (self.root / "design/guide v2.md").unlink()
        self.assertIn("missing-target", self.codes(validate(self.root, [chain])))

    def test_user_supplied_start_can_be_outside_the_entry_route(self):
        self.put("work/draft.md", "[live](board.svg)")
        self.put("work/board.svg", "<svg/>")
        self.assertEqual(validate(self.root, [["work/draft.md", "work/board.svg"]])["issues"], [])

    def test_code_examples_are_not_routes_or_obligations(self):
        self.put("AGENTS.md", "\x60[code](not-here.md)\x60\n<!-- [old](missing.md) -->\n"
                 "~~~md\n<!-- project-os:role-map={bad} -->\n[example](other.md)\n~~~\n"
                 "[Live](brief.md#scope)")
        self.put("brief.md", "# Scope\nUser examples: {{user_name}} and [TODO: translate this].")
        self.assertEqual(validate(self.root)["issues"], [])
        self.assertEqual(validate(self.root, rendered=["brief.md"])["issues"], [])
        self.put("brief.md", "# Scope\n{{PROJECT_NAME}}\n")
        self.assertEqual(validate(self.root)["issues"], [])
        self.assertIn("unresolved-placeholder", self.codes(validate(self.root, rendered=["brief.md"])))

    def test_example_declarations_do_not_override_real_links(self):
        self.put("AGENTS.md", "\x60<!-- project-os:role-map={bad} -->\x60\n"
                 "<!-- retired current_work.md -->\n\x60<!--\x60\n[Live](brief.md)")
        self.put("brief.md", "Current work on this topic.")
        self.put("current_work.md", "")
        self.assertEqual(validate(self.root)["issues"], [])
        self.assertEqual(validate(self.root)["checked_local_links"], 1)
        self.put("AGENTS.md", "<!--   project-os:role-map={}")
        self.assertIn("invalid-role-map", self.codes(validate(self.root)))

    def test_fragments_in_non_markdown_assets_defer_to_the_renderer(self):
        self.put("README.md", "[component](library.html#playback)")
        self.put("library.html", "<html></html>")
        result = validate(self.root)
        self.assertEqual(result["errors"], 0)
        self.assertIn("fragment-not-checked", self.codes(result))

    def test_empty_mapped_plain_text_owner_is_reported(self):
        self.put("AGENTS.md", '<!-- project-os:role-map={"stable_context":"overview.txt"} -->')
        self.put("overview.txt", "")
        self.assertIn("empty-core-file", self.codes(validate(self.root)))

    def test_empty_and_unreadable_mapped_documents(self):
        self.seed({"stable_context": "README.md"})
        self.put("README.md", "")
        self.assertTrue(validate(self.root)["errors"])
        (self.root / "README.md").write_bytes(b"\xff\xfe\x00")
        self.assertIn("unreadable-role-source", self.codes(validate(self.root)))

    def test_mapped_section_and_unrelated_sibling_section(self):
        self.put("AGENTS.md", '<!-- project-os:role-map={"stable_context":"README.md#purpose"} -->')
        self.put("README.md", "# Purpose\n[art](art.svg)\n# Other\n[old](missing.svg)")
        self.put("art.svg", "<svg/>")
        self.assertEqual(validate(self.root)["issues"], [])
        self.assertEqual(validate(self.root, [["README.md#purpose"]])["issues"], [])
        self.put("README.md", "# Different heading")
        self.assertTrue(validate(self.root)["errors"])

    def test_ordinary_links_are_checked_before_opening_protected_targets(self):
        for target in ("../outside.md", "%2e%2e/outside.md", ".git/config", "secrets/private.md",
                       "nested/docs/guide.md", "file:///outside.txt"):
            with self.subTest(target=target):
                self.put("nested/.git", "gitdir: independent")
                self.put("AGENTS.md", "[source](" + target + ")")
                self.assertIn("unsafe-route", self.codes(validate(self.root)))

    def test_asset_destinations_are_never_opened_as_documents(self):
        self.put("guide.md", "[asset](sample.pen)")
        (self.root / "sample.pen").write_bytes(b"\xff\xfe\x00")
        self.assertEqual(validate(self.root, [["guide.md", "sample.pen"]])["issues"], [])

    def test_broken_reference_in_checked_section(self):
        self.put("AGENTS.md", "[source][never-defined]")
        self.assertIn("missing-reference", self.codes(validate(self.root)))

    def test_invalid_role_maps(self):
        for value in ('[]', '{bad}', '{"unknown":"file.md"}', '{"stable_context":null}',
                      '{"stable_context":"A.md","stable_context":"B.md"}',
                      '{"collaboration_rules":"elsewhere.md"}'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                resolve_roles("<!-- project-os:role-map=" + value + " -->")
        with self.assertRaises(ValueError):
            resolve_roles("<!-- project-os:role-map={} -->\n<!-- project-os:role-map={} -->")

    def test_invalid_mapping_reported_by_validator(self):
        self.seed()
        self.put("AGENTS.md", "<!-- project-os:role-map={bad} -->")
        self.assertIn("invalid-role-map", self.codes(validate(self.root)))

    def test_unsafe_owner_is_rejected_before_content_read(self):
        self.seed()
        base = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        allowed = set(CORE_FILES.values())
        original = Path.read_text
        def guarded(path, *args, **kwargs):
            self.assertIn(path.name, allowed)
            self.assertEqual(path.parent, self.root)
            return original(path, *args, **kwargs)
        for source in ("../outside.md", "/outside.md", "C:/outside.md", ".env", ".envrc",
                       ".git/config", "archive/old.md", "secrets/data.md", "docs/key.pem",
                       ".tmp/draft.md", "node_modules/README.md", "docs\\context.md"):
            with self.subTest(source=source):
                self.put("AGENTS.md", base + '\n<!-- project-os:role-map='
                         + json.dumps({"stable_context": source}) + ' -->')
                with patch.object(Path, "read_text", guarded):
                    self.assertIn("unsafe-role-source", self.codes(validate(self.root)))

    def test_nested_repository_owner_rejected(self):
        self.seed()
        self.put("backend/.git", "synthetic gitdir boundary")
        self.put("backend/README.md", "must not be consumed by parent validator")
        self.put("AGENTS.md", '<!-- project-os:role-map={"stable_context":"backend/README.md"} -->')
        self.assertIn("unsafe-role-source", self.codes(validate(self.root)))

    def test_directory_cannot_own_role(self):
        self.seed()
        (self.root / "docs").mkdir()
        self.put("AGENTS.md", '<!-- project-os:role-map={"stable_context":"docs"} -->')
        self.assertIn("missing-core-role", self.codes(validate(self.root)))

    def test_linked_entry_and_junction_owner_rejected(self):
        self.seed()
        with patch.object(Path, "is_symlink", lambda p: p.name == "AGENTS.md"):
            result = validate(self.root)
            self.assertEqual(result["status"], "invalid")
            self.assertIn("unsafe-role-source", self.codes(result))
            self.assertIn("unsafe-role-source", self.codes(validate(self.root, [["#start"]])))
        self.seed({"stable_context": "docs/context.md"})
        with patch.object(Path, "is_junction", lambda p: p.name == "docs", create=True):
            self.assertIn("unsafe-role-source", self.codes(validate(self.root)))

    def test_invalid_external_url(self):
        self.seed()
        for source in ("https://", "https://user:pass@example.invalid/context"):
            self.put("AGENTS.md", '<!-- project-os:role-map='
                     + json.dumps({"stable_context": source}) + ' -->')
            self.assertIn("unsafe-role-source", self.codes(validate(self.root)))

    def test_inspector_boundaries(self):
        for name in ("archive/README.md", "archive/old.md", ".tmp/draft.md", "assets/large.md",
                     "backend/.git/config", "backend/README.md", "node_modules/dep.md",
                     "work/plan.md", "runbooks/publish.md", "tools/helper.md", ".envrc",
                     "credentials.json", "secrets/private.md", ".ssh/private.md", "docs/current.md"):
            self.put(name, "synthetic fixture")
        result = inspect(self.root, 3)
        self.assertEqual(result["nested_repositories"], ["backend"])
        self.assertEqual(result["sensitive_path_candidates"], [".envrc", ".ssh", "credentials.json", "secrets"])
        self.assertEqual(result["archive_boundary_candidates"], ["archive/README.md"])
        self.assertEqual(set(result["documentation_candidates"]),
                         {"work/plan.md", "runbooks/publish.md", "tools/helper.md", "docs/current.md"})

    def test_inspector_junction_not_followed(self):
        self.put("linked/file.md", "must not be discovered")
        with patch.object(Path, "is_junction", lambda p: p.name == "linked", create=True):
            self.assertEqual(inspect(self.root, 3)["documentation_candidates"], [])

    def test_inspector_never_reads_contents(self):
        self.put("docs/spec.md", "opaque")
        with patch.object(Path, "read_text", side_effect=AssertionError("content read")):
            self.assertIn("docs/spec.md", inspect(self.root, 3)["documentation_candidates"])

    def test_no_warning_for_length_or_conditional_runbook(self):
        self.seed()
        path = self.root / "AGENTS.md"
        path.write_text(path.read_text(encoding="utf-8") +
                        "\nRead runbooks/release.md only when publishing.\n", encoding="utf-8")
        self.put("project_context.md", "A maintained fact.\n" * 501)
        self.put("notes.md", "A root document is not itself a governance failure.")
        self.assertEqual(validate(self.root)["issues"], [])

    def test_empty_project_invalid(self):
        self.assertEqual(validate(self.root)["status"], "invalid")

    def test_cli_json_and_exit_status(self):
        self.seed()
        command = [sys.executable, "-B", "-X", "utf8",
                   str(Path(__file__).resolve().parents[1] / "validate_project_os.py"),
                   "--root", str(self.root), "--json"]
        result = subprocess.run(command, text=True, encoding="utf-8", capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["semantic_status"], "not_checked")
        self.put("AGENTS.md", "[broken](missing.md)")
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)
        command[-2] = str(self.root / "missing")
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
