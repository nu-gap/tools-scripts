# Copyright (C) 2026 Gregory Casamento <greg.casamento@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

import argparse
import importlib.machinery
import importlib.util
import json
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "nu-gap"
loader = importlib.machinery.SourceFileLoader("nu_gap", str(SCRIPT))
spec = importlib.util.spec_from_loader(loader.name, loader)
module = importlib.util.module_from_spec(spec)
loader.exec_module(module)


class Commands(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="nu-gap tests ")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = {"name": "example", "branch": "main"}
        self.path = self.root / "example"
        self.args = argparse.Namespace(action="build", transport="https", dry_run=False,
                                       make="make", jobs=2, sudo=False)

    def initialize(self):
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.path)], check=True)
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("remote", "add", "origin", "https://github.com/nu-gap/example.git")
        self.git("commit", "--allow-empty", "-qm", "initial")

    def git(self, *args):
        return module.git(self.path, *args)

    def test_checkout_preserves_dirty_existing_repository(self):
        self.initialize()
        (self.path / "local.txt").write_text("keep me")
        with patch.object(module, "run") as run:
            module.checkout(self.repo, self.root, self.args)
            run.assert_not_called()
        self.assertEqual((self.path / "local.txt").read_text(), "keep me")

    def test_checkout_refuses_unrelated_repository(self):
        self.initialize()
        self.git("remote", "set-url", "origin", "https://github.com/someone/example.git")
        with self.assertRaises(RuntimeError):
            module.checkout(self.repo, self.root, self.args)

    def test_checkout_quotes_paths_and_uses_manifest_branch(self):
        with patch.object(module, "run") as run:
            module.checkout(self.repo, self.root, self.args)
        command = run.call_args.args[0]
        self.assertEqual(command[-1], str(self.path))
        self.assertEqual(command[command.index("--branch") + 1], "main")
        self.assertIn("--recurse-submodules", command)
        self.assertIn("url.https://github.com/.insteadOf=git@github.com:", command)

    def test_checkout_defaults_to_ssh_including_submodules(self):
        with patch.object(module.json, "loads", return_value=[self.repo]), patch.object(module, "run") as run:
            with patch("sys.argv", [str(SCRIPT), "checkout", "--root", str(self.root)]):
                self.assertEqual(module.main(), 0)
        command = run.call_args.args[0]
        self.assertIn("git@github.com:nu-gap/example.git", command)
        self.assertIn("url.git@github.com:.insteadOf=https://github.com/", command)
        self.assertIn("--recurse-submodules", command)

    def test_update_preserves_feature_branch(self):
        self.initialize()
        self.git("checkout", "-qb", "feature")
        with patch.object(module, "run") as run:
            module.update(self.repo, self.root, self.args)
        self.assertEqual(run.call_args_list[0].args[0][-1], "refs/heads/feature")
        self.assertEqual(run.call_args_list[1].args[0], ["git", "-c", "merge.autoStash=false", "merge", "--ff-only", "FETCH_HEAD"])
        self.assertEqual(self.git("branch", "--show-current"), "feature")

    def test_update_defaults_to_existing_remote_transport(self):
        self.initialize()
        for url in ("git@github.com:nu-gap/example", "https://github.com/nu-gap/example.git"):
            with self.subTest(url=url):
                self.git("remote", "set-url", "origin", url)
                with patch.object(module.json, "loads", return_value=[self.repo]), patch.object(module, "run") as run:
                    with patch("sys.argv", [str(SCRIPT), "update", "--root", str(self.root)]):
                        self.assertEqual(module.main(), 0)
                self.assertEqual(run.call_args_list[0].args[0],
                                 ["git", "fetch", url, "refs/heads/main"])

    def test_update_explicit_transport_overrides_remote(self):
        self.initialize()
        for transport in ("ssh", "https"):
            with self.subTest(transport=transport):
                self.args.transport = transport
                with patch.object(module, "run") as run:
                    module.update(self.repo, self.root, self.args)
                self.assertEqual(run.call_args_list[0].args[0][2],
                                 module.repository_url("example", transport))

    def test_update_fast_forward_and_divergence(self):
        self.initialize()
        upstream = self.root / "upstream.git"
        subprocess.run(["git", "clone", "--bare", "-q", str(self.path), str(upstream)], check=True)
        writer = self.root / "writer"
        subprocess.run(["git", "clone", "-q", str(upstream), str(writer)], check=True)
        module.git(writer, "config", "user.name", "Test")
        module.git(writer, "config", "user.email", "test@example.invalid")
        (self.path / "local-build-output").write_text("keep build output")
        module.git(writer, "commit", "--allow-empty", "-qm", "upstream")
        module.git(writer, "push", "origin", "main")
        with patch.object(module, "repository_url", return_value=str(upstream)), patch.object(module, "verify_checkout"):
            module.update(self.repo, self.root, self.args)
            self.assertEqual(self.git("rev-parse", "HEAD"), module.git(writer, "rev-parse", "HEAD"))
            self.assertEqual((self.path / "local-build-output").read_text(), "keep build output")
            self.git("commit", "--allow-empty", "-qm", "local")
            local_head = self.git("rev-parse", "HEAD")
            module.git(writer, "commit", "--allow-empty", "-qm", "remote")
            module.git(writer, "push", "origin", "main")
            with self.assertRaises(module.UpdateSkipped):
                module.update(self.repo, self.root, self.args)
            self.assertEqual(self.git("rev-parse", "HEAD"), local_head)

    def test_update_preserves_edits_and_refuses_overwrites(self):
        self.initialize()
        (self.path / "source").write_text("original")
        self.git("add", "source")
        self.git("commit", "-qm", "source")
        upstream = self.root / "upstream.git"
        subprocess.run(["git", "clone", "--bare", "-q", str(self.path), str(upstream)], check=True)
        writer = self.root / "writer"
        subprocess.run(["git", "clone", "-q", str(upstream), str(writer)], check=True)
        module.git(writer, "config", "user.name", "Test")
        module.git(writer, "config", "user.email", "test@example.invalid")
        (self.path / "source").write_text("local edit")
        (self.path / "output").write_text("local build")
        (writer / "other").write_text("remote addition")
        module.git(writer, "add", ".")
        module.git(writer, "commit", "-qm", "unrelated change")
        module.git(writer, "push", "origin", "main")
        with patch.object(module, "repository_url", return_value=str(upstream)), patch.object(module, "verify_checkout"):
            module.update(self.repo, self.root, self.args)
            self.assertEqual((self.path / "source").read_text(), "local edit")
            self.assertEqual((self.path / "other").read_text(), "remote addition")
            for filename in ("source", "output"):
                (writer / filename).write_text("remote content")
                module.git(writer, "add", ".")
                module.git(writer, "commit", "-qm", "overlap")
                module.git(writer, "push", "origin", "main")
                head = self.git("rev-parse", "HEAD")
                with self.assertRaises(module.UpdateSkipped):
                    module.update(self.repo, self.root, self.args)
                self.assertEqual(self.git("rev-parse", "HEAD"), head)
                self.assertEqual((self.path / "source").read_text(), "local edit" if filename == "source" else "original")
                self.assertEqual((self.path / "output").read_text(), "local build")
                # Restore only the test fixture's tracked edit to isolate the
                # untracked-file collision in the second iteration.
                if filename == "source":
                    (self.path / "source").write_text("original")
            self.assertEqual((self.path / "output").read_text(), "local build")

    def test_skipped_update_is_not_counted_as_success(self):
        repos = [{"name": "divergent"}, {"name": "good"}]
        output = io.StringIO()
        with patch.object(module.json, "loads", return_value=repos), patch.object(module, "update") as update:
            update.side_effect = [module.UpdateSkipped("divergent history"), None]
            with patch("sys.argv", [str(SCRIPT), "update"]), patch("sys.stdout", output), patch("sys.stderr", output):
                self.assertEqual(module.main(), 0)
            self.assertEqual(update.call_count, 2)
        self.assertIn("1 succeeded, 1 skipped, 0 failed", output.getvalue())
        self.assertIn("Skipped repositories: divergent", output.getvalue())

    def test_build_uses_configure_and_special_entry_point(self):
        self.initialize()
        with patch.object(module, "run") as run:
            module.build(dict(self.repo, configure=True, command=["sh", "build.sh"]), self.root, self.args, {})
        self.assertEqual([call.args[0] for call in run.call_args_list], [["sh", "./configure"], ["sh", "build.sh"]])

    def test_all_uses_local_domain_for_make_and_manopen(self):
        result = subprocess.run(
            [str(SCRIPT), "all", "--root", str(self.root), "--dry-run"],
            check=True, text=True, capture_output=True)
        self.assertIn("[stepdown] make GNUSTEP_INSTALLATION_DOMAIN=LOCAL install", result.stdout)
        self.assertIn("[stepdown] make -j 2 GNUSTEP_INSTALLATION_DOMAIN=LOCAL", result.stdout)
        for destination in ("APPS", "TOOLS", "DOC_MAN"):
            self.assertIn("${GNUSTEP_LOCAL_" + destination + "}", result.stdout)
        self.assertNotIn("sudo --", result.stdout)
        self.assertIn("Skipped repositories: libs-berkelium", result.stderr)
        self.assertIn("1 skipped, 0 failed", result.stdout)
        self.assertFalse((self.root / "stepdown").exists())

    def test_sudo_keeps_shared_install_and_unprivileged_build(self):
        result = subprocess.run(
            [str(SCRIPT), "all", "--root", str(self.root), "--dry-run", "--sudo"],
            check=True, text=True, capture_output=True)
        self.assertIn("[stepdown] make -j 2", result.stdout)
        self.assertIn("[stepdown] sudo -- env make GNUSTEP_INSTALLATION_DOMAIN=LOCAL install", result.stdout)
        self.assertIn("${GNUSTEP_LOCAL_APPS}", result.stdout)
        self.assertNotIn("GNUSTEP_INSTALLATION_DOMAIN=USER", result.stdout)

    def test_manifest_has_unique_names_and_libraries_first(self):
        repos = json.loads((SCRIPT.parent / "repositories.json").read_text())
        names = [repo["name"] for repo in repos]
        self.assertEqual(len(names), len(set(names)))
        self.assertLess(names.index("libs-rsskit"), names.index("apps-grr"))
        self.assertLess(names.index("libs-netclasses"), names.index("apps-talksoup"))
        self.assertNotIn("nu-gap.github.io", names)

    def test_dry_run_does_not_create_workspace(self):
        root = self.root / "missing workspace"
        subprocess.run([str(SCRIPT), "checkout", "--root", str(root), "--dry-run"], check=True, stdout=subprocess.DEVNULL)
        self.assertFalse(root.exists())

    def test_failures_are_reported_and_other_repositories_continue(self):
        repos = [{"name": "bad", "branch": "main"}, {"name": "good", "branch": "main"}]
        with patch.object(module.json, "loads", return_value=repos), patch.object(module, "checkout") as checkout:
            checkout.side_effect = [RuntimeError("failure"), None]
            with patch("sys.argv", [str(SCRIPT), "checkout", "--root", str(self.root)]):
                self.assertEqual(module.main(), 1)
            self.assertEqual(checkout.call_count, 2)


if __name__ == "__main__":
    unittest.main()

