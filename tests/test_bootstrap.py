import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from click.testing import CliRunner

from multitool.bootstrap.commands import bootstrap


class BootstrapTests(unittest.TestCase):

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name) / "example projects"
        self.root = self.parent / "demo_tool"
        self.runner = CliRunner()

    def create(self, *options):
        return self.runner.invoke(bootstrap, ["demo_tool", str(self.parent), *options])

    def run_project(self, *args):
        result = subprocess.run([sys.executable, "-m", self.root.name, *args], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_default_project(self):
        result = self.create()
        self.assertEqual(result.exit_code, 0, result.exception)
        self.assertIn("Hello from demo_tool!", self.run_project("hello"))
        self.assertIn("Hello, Ada!", self.run_project("greet", "Ada"))
        self.assertIn("api-post", self.run_project("--help"))
        self.assertIn("demo_tool.request", self.run_project("rest-examples"))
        self.assertIn('demo_tool = "demo_tool.__main__:main"', (self.root / "pyproject.toml").read_text())

    def test_examples_and_destination(self):
        result = self.create()
        self.assertIn(str(self.root), result.output)
        self.assertIn("python -m demo_tool hello", result.output)
        self.assertIn("python -m demo_tool hello", (self.root / "README.md").read_text())
        self.assertNotIn("{{", self.run_project("rest-examples"))
        self.assertIn("Submodule", (self.root / "demo_tool/submodule/__init__.py").read_text())

    def test_minimal(self):
        result = self.create("--template", "minimal")
        self.assertEqual(result.exit_code, 0, result.exception)
        self.assertIn("python -m demo_tool run --help", result.output)
        self.assertIn("TODO", self.run_project("run", "--help"))
        self.assertNotIn("greet", self.run_project("--help"))
        self.assertFalse((self.root / "tests").exists())
        self.assertNotIn("requests", (self.root / "pyproject.toml").read_text())
        self.assertFalse((self.root / "demo_tool/request.py").exists())
        self.assertNotIn("api-get", self.run_project("--help"))

    def test_custom_stubs(self):
        result = self.create("--minimal", "-c", "build", "--subcommand", "dry-run")
        self.assertEqual(result.exit_code, 0, result.exception)
        for cmd in ("build", "dry-run"):
            self.assertIn("TODO", self.run_project(cmd, "--help"))
        self.assertNotIn("  run ", self.run_project("--help"))
        self.assertFalse((self.root / "tests").exists())

    def test_split_preview_matches_files(self):
        parent = self.parent
        for template in ("default", "api", "minimal"):
            with self.subTest(template=template):
                self.parent = parent / template
                self.root = self.parent / "demo_tool"
                args = ("--template", template, "--split-commands", "-c", "dry-run", "-c", "build")
                preview = self.create(*args, "--dry-run")
                self.assertEqual(preview.exit_code, 0, preview.exception)
                self.assertFalse(self.parent.exists())
                created = self.create(*args)
                self.assertEqual(created.exit_code, 0, created.exception)
                files = {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()}
                self.assertEqual(files, {line.strip() for line in preview.output.splitlines()[1:]})
                self.assertIn(".venv/", (self.root / ".gitignore").read_text())
                self.assertIn("demo_tool/submodule/cmd_dry_run.py", files)
                self.assertIn("demo_tool/submodule/cmd_build.py", files)
                self.assertIn("TODO", self.run_project("dry-run", "--help"))
                if template == "default":
                    self.assertIn("Hello, Ada!", self.run_project("greet", "Ada"))
                if template != "minimal":
                    self.assertIn("demo_tool/submodule/cmd_api_get.py", files)
                    self.assert_generated_tests(template)

    def assert_generated_tests(self, template):
        command = "python -m unittest discover -s tests -v"
        self.assertIn(command, (self.root / "README.md").read_text())
        tests = subprocess.run([sys.executable, *command.split()[1:]], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(tests.returncode, 0, tests.stderr)
        self.assertIn("test_api_get", tests.stderr)
        if template == "default":
            self.assertIn("test_greet", tests.stderr)

    def test_generated_tests(self):
        for template in ("default", "api"):
            with self.subTest(template=template):
                self.parent = self.parent / template
                self.root = self.parent / "demo_tool"
                result = self.create("--template", template, "-c", "build")
                self.assertEqual(result.exit_code, 0, result.exception)
                self.assertIn("TODO", self.run_project("build", "--help"))
                self.assertIn("python -m unittest discover -s tests -v", result.output)
                self.assert_generated_tests(template)

    def test_invalid_commands(self):
        for options in (("-c", "bad name"), ("-c", "hello"), ("-c", "a", "-c", "a"), ("--minimal", "--template", "api")):
            with self.subTest(options=options):
                self.assertEqual(self.create(*options).exit_code, 2)
                self.assertFalse(self.parent.exists())

    def test_api(self):
        result = self.create("--template", "api")
        self.assertEqual(result.exit_code, 0, result.exception)
        self.assertIn("python -m demo_tool api-get", result.output)
        self.assertIn("requests", (self.root / "pyproject.toml").read_text())
        self.assertIn("--insecure", self.run_project("api-get", "--help"))
        self.assertNotIn("greet", self.run_project("rest-examples"))
        self.assertNotIn("hello", self.run_project("--help"))

    def test_try_it_lists_every_generated_command(self):
        for template in ("default", "minimal", "api"):
            with self.subTest(template=template):
                name = "demo_" + template
                result = self.runner.invoke(bootstrap, [name, str(self.parent), "--template", template])
                self.assertEqual(result.exit_code, 0, result.exception)
                self.root = self.parent / name
                help_text = self.run_project("--help").split("Commands:", 1)[1]
                commands = [line.split()[0] for line in help_text.splitlines() if line.strip()]
                prefix = f"python -m {name} "
                for text in (result.output.split("Try it:", 1)[1], (self.root / "README.md").read_text()):
                    examples = [line.strip()[len(prefix):] for line in text.splitlines() if line.strip().startswith(prefix)]
                    self.assertEqual(examples[0], "--help")
                    self.assertCountEqual([example.split()[0] for example in examples[1:]], commands)

    def test_invalid_inputs_create_nothing(self):
        for name in ("bad-name", "../outside", "class", "123", "click", "requests"):
            with self.subTest(name=name):
                result = self.runner.invoke(bootstrap, [name, str(self.parent)])
                self.assertNotEqual(result.exit_code, 0)
        self.assertEqual(self.create("--template", "unknown").exit_code, 2)
        self.assertFalse(self.parent.exists())

    def test_existing_directory_is_untouched(self):
        self.root.mkdir(parents=True)
        config = self.root / "pyproject.toml"
        config.write_text("keep me")
        self.assertNotEqual(self.create().exit_code, 0)
        self.assertEqual(config.read_text(), "keep me")
        self.assertEqual(list(self.root.iterdir()), [config])

    def test_default_directory_and_silent(self):
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.parent.parent)
        result = self.runner.invoke(bootstrap, ["demo", "--silent"])
        self.assertEqual(result.exit_code, 0, result.exception)
        self.assertEqual(result.output, "")
        self.assertTrue(Path("demo/demo/__main__.py").is_file())
