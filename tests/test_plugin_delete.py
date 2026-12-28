import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from click.testing import CliRunner

from multitool import __main__ as main
from multitool.plugins import commands


class PluginRemovalTests(unittest.TestCase):
    url = "https://example.org/team/tools.git"

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "plugins"
        self.root.mkdir()
        self.config = self.root / "config"
        change = patch.multiple(commands, MULTITOOL_PLUGINS_DIRECTORY=self.root,
                                MULTITOOL_PLUGINS_CONFIG_FILE=self.config,
                                MULTITOOL_PLUGINS_INIT_FILE=self.root / "__init__.py")
        change.start()
        self.addCleanup(change.stop)
        self.runner = CliRunner()

    def delete(self, target, *args, answer="y"):
        return self.runner.invoke(commands.plugins, ["delete", target, *args], input=answer + "\n")

    def test_local_plugin_without_config(self):
        folder = self.root / "demo"
        folder.mkdir()
        (folder / "__init__.py").touch()
        result = self.delete("demo", answer="n")
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn(str(folder.resolve()), result.output)
        self.assertTrue(folder.exists())
        self.assertEqual(self.delete("demo").exit_code, 0)
        self.assertFalse(folder.exists())
        self.assertFalse(self.config.exists())

    def test_source_by_key_or_url_only_deletes_matching_directory(self):
        for name in ("custom", "other", "orphan"):
            (self.root / name / ".git").mkdir(parents=True)
        commands.write_config({"custom": self.url, "other": "https://example.org/other"})
        self.delete("custom", answer="n")
        self.assertTrue((self.root / "custom").exists())
        self.assertIn("custom", commands.read_config())
        result = self.delete(self.url.removesuffix(".git"), "--yes")
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(list(commands.read_config()), ["other"])
        self.assertFalse((self.root / "custom").exists())
        self.assertTrue((self.root / "other").exists())
        self.assertEqual(self.delete("other").exit_code, 0)
        self.assertEqual(commands.read_config(), {})
        self.assertTrue((self.root / "orphan").is_dir())

    def test_remove_still_keeps_files(self):
        (self.root / "custom" / ".git").mkdir(parents=True)
        commands.write_config({"custom": self.url})
        result = self.runner.invoke(commands.plugins, ["remove", self.url])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(commands.read_config(), {})
        self.assertNotIn("plugins update", result.output)
        self.assertIn("multitool plugins prune", result.output)
        self.assertIn("all unconfigured Git plugin repositories", result.output)
        self.assertTrue((self.root / "custom").exists())

    def test_duplicate_urls_require_explicit_key(self):
        sources = {"first": self.url, "second": self.url}
        commands.write_config(sources)
        result = self.delete(self.url, "--yes")
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("Multiple sources", result.output)
        self.assertEqual(commands.read_config(), sources)

    def test_source_not_yet_installed(self):
        self.config.write_text(f"[sources]\ncustom = {self.url}\n[other]\nkeep = yes\n")
        self.assertEqual(self.delete("custom").exit_code, 0)
        self.assertEqual(commands.read_config("other"), {"keep": "yes"})
        self.assertEqual(commands.read_config(), {})

    def test_refuses_unknown_paths_and_non_plugins(self):
        (self.root / "notes").mkdir()
        (self.root / "__init__.py").touch()
        commands.write_config({"../outside": self.url})
        for target in ("missing", "notes", ".", "..", str(self.root), self.url):
            with self.subTest(target=target):
                self.assertNotEqual(self.delete(target, "--yes").exit_code, 0)
        self.assertTrue((self.root / "notes").exists())
        self.assertIn("../outside", commands.read_config())

    def test_rejects_symlink(self):
        try:
            (self.root / "link").symlink_to(self.root.parent, target_is_directory=True)
        except OSError:
            self.skipTest("Directory symlinks unavailable")
        commands.write_config({"link": self.url})
        self.assertNotEqual(self.delete("link", "--yes").exit_code, 0)
        self.assertTrue((self.root / "link").is_symlink())
        self.assertIn("link", commands.read_config())

    def test_failed_delete_keeps_source(self):
        (self.root / "custom" / ".git").mkdir(parents=True)
        commands.write_config({"custom": self.url})
        with patch.object(commands.shutil, "rmtree", side_effect=PermissionError("denied")):
            result = self.delete("custom", "--yes")
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("denied", result.output)
        self.assertIn("custom", commands.read_config())

    def test_delete_does_not_import_broken_plugins(self):
        folder = self.root / "broken"
        folder.mkdir()
        (folder / "__init__.py").write_text("raise RuntimeError()")
        with patch.object(sys, "argv", ["multitool", "plugins", "delete", "broken", "--yes", "--silent"]), \
             patch.object(main, "configure_root_logger"), patch.object(main, "MULTITOOL_PLUGINS_DIRECTORY", self.root):
            with self.assertRaises(SystemExit) as exit_status:
                main.main()
        self.assertEqual(exit_status.exception.code, 0)
        self.assertFalse(folder.exists())

    @patch.object(commands, "HAS_GIT", True)
    def test_prune_previews_all_targets_and_defaults_to_no(self):
        for name in ("old", "unused", "keep.git"):
            (self.root / name / ".git").mkdir(parents=True)
        commands.write_config({"keep.git": self.url})
        result = self.runner.invoke(commands.plugins, ["prune", "--silent"], input="\n")
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("uncommitted", result.output)
        self.assertNotIn("keep.git", result.output)
        for name in ("old", "unused"):
            self.assertIn(str(self.root.resolve() / name), result.output)
            self.assertTrue((self.root / name).exists())
        result = self.runner.invoke(commands.plugins, ["prune"], input="y\n")
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertFalse((self.root / "old").exists())
        self.assertFalse((self.root / "unused").exists())
        self.assertTrue((self.root / "keep.git").exists())

    @patch.object(commands, "HAS_GIT", True)
    def test_prune_yes_and_no_targets(self):
        (self.root / "old" / ".git").mkdir(parents=True)
        (self.root / "local").mkdir()
        result = self.runner.invoke(commands.plugins, ["prune", "--yes"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertFalse((self.root / "old").exists())
        self.assertTrue((self.root / "local").exists())
        result = self.runner.invoke(commands.plugins, ["prune"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Nothing to prune", result.output)

    @patch.object(commands, "HAS_GIT", True)
    @patch.object(commands.click, "edit", return_value=None)
    def test_configure_apply_confirms_pruning(self, edit):
        folder = self.root / "old"
        (folder / ".git").mkdir(parents=True)
        result = self.runner.invoke(commands.plugins, ["configure", "-a"], input="n\n")
        self.assertNotEqual(result.exit_code, 0)
        self.assertTrue(folder.exists())
        result = self.runner.invoke(commands.plugins, ["configure", "-a", "-y"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertFalse(folder.exists())
