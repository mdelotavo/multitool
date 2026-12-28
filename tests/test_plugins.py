import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from click.testing import CliRunner

from multitool.plugins import commands
from multitool.utils import load_plugins


class PluginTests(unittest.TestCase):

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for key, value in [("MULTITOOL_PLUGINS_DIRECTORY", self.root), ("init", lambda: None)]:
            change = patch.object(commands, key, value)
            change.start()
            self.addCleanup(change.stop)
        self.runner = CliRunner()

    def create(self, *args):
        return self.runner.invoke(commands.plugins, ["new", *args])

    def test_generated_plugin_loads_and_runs(self):
        for form, kind in [("string", str), ("array", list)]:
            result = self.create(form, "--requires-format", form)
            self.assertEqual(result.exit_code, 0, result.output)
            self.assertIn("~/.multitool/plugins/", result.output)
            self.assertIn("destination system", result.output)
            folder = self.root / form
            info = json.loads((folder / "multitool-info.json").read_text())
            self.assertIsInstance(info["Requires"], kind)
            plugins = {}
            load_plugins(folder / "__init__.py", plugins)
            result = self.runner.invoke(plugins[form], ["hello", "Hi", "--format", "json", "-vv"])
            self.assertEqual(json.loads(result.output)["verbose"], 2)

    def test_reject_invalid_or_existing_names(self):
        self.assertEqual(self.create("bad-name").exit_code, 1)
        self.assertEqual(self.create("sample").exit_code, 0)
        self.assertEqual(self.create("sample").exit_code, 1)

    @patch("requests.get")
    def test_selected_templates(self, get):
        get.return_value.json.return_value = {"ok": True}
        for template, args in [("minimal", ["greet", "Ada"]), ("api", ["fetch", "https://example.org/data"])]:
            name = f"my_{template}_tool"
            result = self.create(name, "--template", template)
            self.assertEqual(result.exit_code, 0, result.exception)
            plugins = {}
            folder = self.root / name
            load_plugins(folder / "__init__.py", plugins)
            info = json.loads((folder / "multitool-info.json").read_text())
            self.assertEqual("requests" in info["Requires"], template == "api")
            command = plugins[name]
            result = self.runner.invoke(command, args)
            self.assertEqual(result.exit_code, 0, result.exception)
            if template == "minimal":
                self.assertIn("Ada", result.output)
            else:
                self.assertEqual(json.loads(result.output), {"ok": True})
                get.assert_called_once_with(args[1], timeout=10)

    def test_duplicate_click_name_preserves_first_command(self):
        plugins = {}
        for name in ("first", "second"):
            folder = self.root / name
            folder.mkdir()
            (folder / "__init__.py").write_text(
                f'import click\n__all__ = ["{name}"]\n@click.command("hello")\n'
                f'def {name}():\n    click.echo("{name}")\n',
                encoding="utf-8",
            )

        load_plugins(self.root / "first" / "__init__.py", plugins)
        with self.assertRaisesRegex(RuntimeError, r"Command:\s+hello"):
            load_plugins(self.root / "second" / "__init__.py", plugins)
        self.assertEqual(list(plugins), ["first"])
        self.assertEqual(self.runner.invoke(plugins["first"]).output, "first\n")

    def test_duplicate_export_with_different_click_names_is_rejected(self):
        plugins = {}
        for name in ("first", "second"):
            folder = self.root / name
            folder.mkdir()
            (folder / "__init__.py").write_text(
                f'import click\n__all__ = ["shared"]\n@click.command("{name}")\ndef shared(): pass\n',
                encoding="utf-8",
            )

        load_plugins(self.root / "first" / "__init__.py", plugins)
        with self.assertRaisesRegex(RuntimeError, r"Command:\s+shared"):
            load_plugins(self.root / "second" / "__init__.py", plugins)
        self.assertEqual(plugins["shared"].name, "first")

    def test_distinct_groups_can_share_subcommands(self):
        plugins = {}
        for name in ("first", "second"):
            result = self.create(name, "--template", "minimal")
            self.assertEqual(result.exit_code, 0, result.output)
            load_plugins(self.root / name / "__init__.py", plugins)
            self.assertEqual(self.runner.invoke(plugins[name], ["greet", "Ada"]).output, "Hello, Ada!\n")

    def test_unknown_template_creates_nothing(self):
        self.assertEqual(self.create("demo", "--template", "missing").exit_code, 2)
        self.assertFalse((self.root / "demo").exists())

    @patch("requests.get")
    def test_printed_examples_run_through_click(self, get):
        import shlex

        import click

        get.return_value.json.return_value = {}
        templates = ["default", "minimal", "api"]
        if sys.version_info >= (3, 15):
            templates.append("modern")
        for template in templates:
            name = "test_" + template
            result = self.create(name, "--template", template)
            examples = [line.strip() for line in result.output.splitlines() if line.strip().startswith("multitool run ")]
            self.assertEqual(len(examples), 2)
            plugins = {}
            load_plugins(self.root / name / "__init__.py", plugins)
            run = click.Group("run")
            run.add_command(plugins[name])
            for example in examples:
                args = shlex.split(example)[2:]
                self.assertEqual(args[0], name.replace("_", "-"))
                invoked = self.runner.invoke(run, args)
                self.assertEqual(invoked.exit_code, 0, invoked.output)

    def test_modern_lookup(self):
        result = self.create("settings", "--template", "modern")
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Python 3.15", result.output)
        folder = self.root / "settings"
        info = json.loads((folder / "multitool-info.json").read_text())
        self.assertEqual(info["Requires-Python"], ">=3.15")
        self.assertIn("Python 3.15", (folder / "README.md").read_text())
        plugins = {}
        load_plugins(folder / "__init__.py", plugins)
        command = plugins["settings"]

        def lookup(document):
            return self.runner.invoke(command, ["lookup", document, "key"])

        if sys.version_info < (3, 15):
            result = lookup("{}")
            self.assertEqual(result.exit_code, 1)
            self.assertIn("requires Python 3.15", result.output)
            return

        for value in ("null", "false", "0", '"hello"'):
            with self.subTest(value=value):
                result = lookup('{"key":' + value + '}')
                self.assertEqual(result.exit_code, 0, result.exception)
                self.assertEqual(result.output.strip(), value)
        self.assertIn("Key 'key' not found", lookup("{}").output)
        for document in ("[]", "{"):
            result = lookup(document)
            self.assertEqual(result.exit_code, 2)
            self.assertIn("DOCUMENT", result.output)
