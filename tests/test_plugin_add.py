import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from click.testing import CliRunner

from multitool.plugins import commands


class PluginAddTests(unittest.TestCase):
    url = "https://example.org/team/tools.git"

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / "config"
        paths = patch.multiple(commands, MULTITOOL_PLUGINS_DIRECTORY=self.root,
                               MULTITOOL_PLUGINS_CONFIG_FILE=self.config,
                               MULTITOOL_PLUGINS_INIT_FILE=self.root / "__init__.py")
        paths.start()
        self.addCleanup(paths.stop)

    def test_add_reminds_user_to_apply_changes(self):
        runner = CliRunner()
        result = runner.invoke(commands.plugins, ["add", self.url])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(commands.read_config(), {"tools": self.url})
        self.assertIn("Run `multitool plugins update` to apply changes.", result.output)
        self.assertFalse((self.root / "tools").exists())

        duplicate = runner.invoke(commands.plugins, ["add", self.url])
        self.assertNotEqual(duplicate.exit_code, 0)
        self.assertNotIn("multitool plugins update", duplicate.output)
