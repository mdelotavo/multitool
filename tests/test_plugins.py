import json
import shlex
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

    def test_new_shows_source_commands_before_manual_configuration(self):
        result = self.create("my_tool")
        self.assertEqual(result.exit_code, 0, result.output)
        examples = [line.strip() for line in result.output.splitlines() if line.strip().startswith("multitool plugins ")]
        self.assertEqual(examples, [
            "multitool plugins add https://github.com/YOUR_USER/my_tool.git",
            "multitool plugins update",
            "multitool plugins delete my_tool",
            "multitool plugins remove my_tool",
            "multitool plugins configure",
        ])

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
            for requirement in ("click>=8.5.1", "click-aliases>=1.0.7", "click-option-group>=0.5.10", "GitPython>=3.2.1"):
                self.assertIn(requirement, info["Requires"])
            self.assertEqual("requests>=2.34.2" in info["Requires"], template == "api")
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
        import click

        get.return_value.json.return_value = {}
        templates = ["default", "minimal", "api"]
        if sys.version_info >= (3, 15):
            templates.append("modern")
        for template in templates:
            name = "test_" + template
            result = self.create(name, "--template", template)
            examples = [line.strip() for line in result.output.splitlines() if line.strip().startswith("multitool run ")]
            self.assertTrue(examples[0].endswith(" --help"))
            plugins = {}
            load_plugins(self.root / name / "__init__.py", plugins)
            self.assertCountEqual([shlex.split(line)[3] for line in examples[1:]], plugins[name].commands)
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

    def test_modern_guide(self):
        result = self.create("my_tools", "--template", "modern")
        self.assertEqual(result.exit_code, 0, result.output)
        folder = self.root / "my_tools"
        guide = (folder / "README.md").read_text(encoding="utf-8")
        for line in guide.splitlines():
            if line.startswith("multitool run my-tools "):
                self.assertIn("  " + line, result.output.splitlines())
        for minor in range(6, 16):
            self.assertIn(f"Python 3.{minor}", guide)
        plugins = {}
        load_plugins(folder / "__init__.py", plugins)
        command = plugins["my_tools"]
        if sys.version_info < (3, 15):
            result = self.runner.invoke(command, ["batch", "one"])
            self.assertIn("requires Python 3.15", result.output)
            return

        expected = {
            "progress": "3/4 (75.0%)",
            "summary": "3 events, 2 services",
            "logs": '{"api": {"error": 2}, "web": {"ok": 1}}',
            "local-time": "2025-01-01 12:00 UTC",
            "deltas": '{"b": 3, "c": -1}',
            "validate": "2 valid documents",
            "snapshot": "hello",
            "defaults": '{"timeout": 10, "retries": 2}',
            "route": "retry",
            "config": "staging",
            "batch": '[["a", "b"], ["c"]]',
            "override": "staging -> production",
            "html": "<h1>Tom &amp; Ana</h1>",
            "labels": '["red", "blue", "green"]',
            "lookup": "false",
        }
        self.assertEqual(set(command.commands), set(expected))
        for line in guide.splitlines():
            if line.startswith("multitool run my-tools "):
                args = shlex.split(line)[3:]
                result = self.runner.invoke(command, args)
                self.assertEqual(result.exit_code, 0, result.exception)
                self.assertEqual(result.output.strip(), expected.pop(args[0]))
        self.assertFalse(expected)
        for args, message in [
            (["batch", "--strict", "a"], "incomplete"),
            (["deltas", "a,b", "1"], "same length"),
            (["validate", "bad"], "Invalid JSON"),
            (["local-time", "No/SuchZone"], "Unknown time zone"),
        ]:
            result = self.runner.invoke(command, args)
            self.assertNotEqual(result.exit_code, 0)
            self.assertIn(message, result.output)
        debug = self.runner.invoke(command, ["logs", "--debug", "api:error"])
        self.assertIn("service='api'", debug.output)
        self.assertEqual(self.runner.invoke(command, ["snapshot", "hi"]).output, "hi\n")
        for args in (["batch", "--size", "0", "a"], ["config", "bad"], ["route", "999"]):
            self.assertEqual(self.runner.invoke(command, args).exit_code, 2)
