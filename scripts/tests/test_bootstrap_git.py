"""Exercise the new-project boundary in real disposable Git repositories."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from bootstrap_git import git, initialize
from validate_project_os import validate


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="bootstrap-git-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        if git(self.root, "rev-parse", "--show-toplevel").returncode == 0:
            self.fail("Run Git bootstrap tests with TMP outside a checkout.")

    def put(self, name, body):
        (self.root / name).write_text(body, encoding="utf-8")

    def test_real_fresh_bootstrap_without_publication(self):
        command = [sys.executable, "-B", str(SCRIPTS / "bootstrap_git.py"), "--root", str(self.root)]
        self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
        self.assertEqual(list(self.root.iterdir()), [])
        subprocess.run([*command, "--init-project"], check=True, capture_output=True)
        guide = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn(self.root.name, guide)
        for word in ("_scratch/", "research", "写入范围", "明确授权"):
            self.assertIn(word, guide)
        for word in ("{{", "current_work", "Veliso", "E:/", "ZimaBlue1226", "Orca", "Gemini", "后台子代理限"):
            self.assertNotIn(word, guide)
        self.assertEqual({f.name for f in self.root.iterdir()}, {".git", ".gitignore", "AGENTS.md"})
        report = validate(self.root, new_project=True)
        self.assertEqual(report["errors"], 0)
        self.assertEqual([i["code"] for i in report["issues"]], ["scope-review"])
        self.assertEqual(git(self.root, "branch", "--show-current").stdout.strip(), "main")
        self.assertEqual(git(self.root, "ls-files").stdout, "")
        self.assertEqual(git(self.root, "remote").stdout, "")
        self.assertNotEqual(git(self.root, "rev-parse", "--verify", "HEAD").returncode, 0)
        self.assertFalse((self.root / "current_work.md").exists())

    def test_preserve_project_guide_before_and_after_init(self):
        custom = "# 研究指南\n\n评审意见写在稿旁。\n"
        self.put("AGENTS.md", custom)
        existing = (self.root / "AGENTS.md").read_bytes()
        initialize(self.root, seed_agents=True)
        self.assertEqual((self.root / "AGENTS.md").read_bytes(), existing)
        report = validate(self.root, new_project=True)
        self.assertEqual(report["errors"], 0)
        self.assertEqual(report["issues"], [])
        self.assertEqual(validate(self.root)["issues"], [])
        self.put("AGENTS.md", "Locally edited")
        initialize(self.root, seed_agents=True)
        self.assertEqual((self.root / "AGENTS.md").read_text(), "Locally edited")

    def test_git_only_and_custom_validation_route_do_not_hide_a_missing_guide(self):
        initialize(self.root)
        self.put("README.md", "Read me.")
        self.assertEqual(validate(self.root)["issues"], [])
        report = validate(self.root, [["README.md"]], new_project=True)
        self.assertEqual([(i["code"], i["path"]) for i in report["issues"]],
                         [("missing-target", "AGENTS.md")])
        self.assertFalse((self.root / "AGENTS.md").exists())
        self.put("AGENTS.md", "{{WORKING_AGREEMENTS_THAT_AFFECT_ACTION}}")
        self.assertIn("unresolved-placeholder", {i["code"] for i in validate(
            self.root, [["README.md"]], new_project=True)["issues"]})
        self.put("AGENTS.md", "See the [draft](missing.md).")
        self.assertEqual(validate(self.root, [["README.md"]], new_project=True)["errors"], 1)

    def test_project_guide_can_be_localized_without_template_phrases(self):
        initialize(self.root, seed_agents=True)
        self.put("AGENTS.md", "Compare observations against [study notes](notes.md).")
        self.put("notes.md", "Research")
        report = validate(self.root, new_project=True)
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["checked_local_links"], 1)

    def test_disposable_link_cannot_be_the_only_source(self):
        initialize(self.root, seed_agents=True)
        (self.root / "_scratch").mkdir()
        self.put("_scratch/draft.md", "Draft")
        self.put("AGENTS.md", "[Source](_scratch/draft.md)")
        self.assertEqual(validate(self.root, new_project=True)["errors"], 1)

    def test_history_link_checks_existence_without_reading_archive(self):
        (self.root / "archive").mkdir()
        self.put("AGENTS.md", "[History](archive/notes.md)")
        self.assertEqual(validate(self.root)["errors"], 1)
        (self.root / "archive/notes.md").write_bytes(b"\xff")
        self.assertEqual(validate(self.root)["issues"], [])
        self.assertGreater(validate(self.root, [["archive/notes.md"]])["errors"], 0)
        self.put("AGENTS.md", "[History](archive/../.env)")
        self.assertGreater(validate(self.root)["errors"], 0)

    def test_unsafe_guide_path_fails_before_creating_git(self):
        (self.root / "AGENTS.md").mkdir()
        with self.assertRaises(ValueError):
            initialize(self.root, seed_agents=True)
        self.assertFalse((self.root / ".git").exists())

    def test_utf8_cli_with_legacy_stdio(self):
        folder = self.root / "录音🎙"
        folder.mkdir()
        def cli(script, *args):
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / script),
                                    "--root", str(folder), *args], capture_output=True,
                                    env={**os.environ, "PYTHONIOENCODING": "gbk"})
            self.assertNotIn(b"Traceback", result.stderr)
            return result.returncode, result.stdout.decode("utf-8")
        code, output = cli("bootstrap_git.py", "--init-project")
        self.assertEqual(code, 0)
        self.assertIn(folder.name, output)
        self.assertIn(folder.name, cli("inspect_project.py")[1])
        (folder / "AGENTS.md").write_text("[录音](复核🎙.md)", encoding="utf-8")
        code, output = cli("validate_project_os.py")
        self.assertEqual(code, 1)
        self.assertIn("复核🎙.md", output)

    def test_preserve_ignore_and_repeat(self):
        self.put(".gitignore", "# team\nexports/")
        initialize(self.root)
        baseline = (self.root / ".gitignore").read_bytes()
        self.assertEqual(baseline.splitlines()[:2], [b"# team", b"exports/"])
        initialize(self.root)
        self.assertEqual(baseline, (self.root / ".gitignore").read_bytes())
        self.assertEqual(git(self.root, "check-ignore", "-q", "exports/file").returncode, 0)

    def test_existing_checkout_and_subfolder(self):
        self.assertEqual(git(self.root, "init", "-b", "trunk").returncode, 0)
        self.put(".gitignore", "custom/")
        self.put("README.md", "Keep me")
        git(self.root, "add", "--", "README.md")
        original = git(self.root, "status", "--porcelain").stdout
        nested = self.root / "sub"
        nested.mkdir()
        initialize(nested, seed_agents=True)
        initialize(self.root, seed_agents=True)
        self.assertFalse((self.root / "AGENTS.md").exists())
        self.assertEqual(list(nested.iterdir()), [])
        self.assertEqual(git(self.root, "branch", "--show-current").stdout.strip(), "trunk")
        self.assertEqual((self.root / ".gitignore").read_text(), "custom/")
        self.assertEqual(git(self.root, "status", "--porcelain").stdout, original)

    def test_read_only_checks_and_legacy_compatibility(self):
        self.put("AGENTS.md", "See [handoff](current_work.md).")
        self.put("current_work.md", "Older work still in use.")
        self.assertEqual(validate(self.root)["issues"], [])
        codes = {item["code"] for item in validate(self.root, new_project=True)["issues"]
                 if item["severity"] == "error"}
        self.assertEqual(codes, {"git-bootstrap", "retired-handoff"})
        self.assertFalse((self.root / ".git").exists())
        self.assertFalse((self.root / ".gitignore").exists())
        self.assertEqual((self.root / "current_work.md").read_text(), "Older work still in use.")

    def test_missing_ignore_protection_fails_new_project_check(self):
        initialize(self.root, seed_agents=True)
        self.put(".gitignore", "_scratch/\n!.env.local\n")
        issues = validate(self.root, new_project=True)["issues"]
        self.assertEqual([i["code"] for i in issues if i["severity"] == "error"], ["git-bootstrap"])
        self.assertEqual([i["code"] for i in issues if i["severity"] == "review"], ["scope-review"])

    def test_invalid_gitfile_and_environment_are_not_reinitialized(self):
        with patch("bootstrap_git.os") as env, self.assertRaises(ValueError):
            env.environ = {"GIT_DIR": "elsewhere"}
            initialize(self.root)
        self.put(".git", "invalid")
        with self.assertRaises(ValueError):
            initialize(self.root)
        self.assertFalse((self.root / ".gitignore").exists())

    def test_protect_junctions_and_misplaced_ignore(self):
        with patch.object(Path, "is_junction", lambda p: p == self.root), self.assertRaises(ValueError):
            initialize(self.root)
        (self.root / ".gitignore").mkdir()
        with self.assertRaises(ValueError):
            initialize(self.root)
        self.assertFalse((self.root / ".git").exists())
