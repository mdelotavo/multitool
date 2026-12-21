import builtins
import http.client
import logging
import unittest
from unittest.mock import Mock, patch

import click
from click.testing import CliRunner

from multitool import console
from multitool.verbose import common_verbose_options


class VerboseTests(unittest.TestCase):

    @patch.object(http.client.HTTPConnection, "debuglevel", 0)
    @patch.object(builtins, "MULTITOOL_TOGGLE_VERBOSE", 0)
    def test_http_trace_and_explicit_level_two_messages(self):
        self.addCleanup(logging.getLogger().setLevel, logging.getLogger().level)

        @click.command()
        @common_verbose_options
        def probe(verbose):
            connection = http.client.HTTPConnection("example.org")
            connection.sock = Mock()
            connection.send(b"sample request")
            console.echo("details", level=2)

        runner = CliRunner()
        quiet = runner.invoke(probe, [])
        once = runner.invoke(probe, ["-v"])
        twice = runner.invoke(probe, ["-vv"])
        for result in [quiet, once, twice]:
            self.assertEqual(result.exit_code, 0, result.exception)
        self.assertEqual(quiet.output, "")
        self.assertIn("sample request", once.output)
        self.assertEqual(twice.output, once.output + "details\n")
        self.assertIn("-vv", runner.invoke(probe, ["--help"]).output)
