import json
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

    def test_unknown_template_creates_nothing(self):
        self.assertEqual(self.create("demo", "--template", "missing").exit_code, 2)
        self.assertFalse((self.root / "demo").exists())

    @patch("requests.get")
    def test_printed_examples_run_through_click(self, get):
        import shlex

        import click

        get.return_value.json.return_value = {}
        for template in ("default", "minimal", "api"):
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
