import keyword
import re
import shlex
from pathlib import Path
from textwrap import indent

import click

from multitool import console
from multitool.bootstrap.templates import TEMPLATES, create_project
from multitool.silent import common_silent_options
from multitool.verbose import common_verbose_options


@click.command(help="Create a standalone Python CLI project.")
@click.argument("name")
@click.argument("directory", type=click.Path(file_okay=False, path_type=Path), default=".")
@click.option(
  "--template",
  type=click.Choice(list(TEMPLATES)),
  default="default",
  show_default=True,
  help="Generate a full example, command stubs or an API client.",
)
@click.option("--minimal", is_flag=True, help="Generate only stubs (same as --template minimal).")
@click.option(
  "-c", "--subcommand", multiple=True, metavar="NAME",
  help="Add a command stub. Repeat for multiple commands, e.g. -c build -c dry-run.",
)
@click.option("--dry-run", is_flag=True, help="List planned files without writing anything.")
@click.option("--split-commands", is_flag=True, help="Generate one Python module per command.")
@common_silent_options
@common_verbose_options
def bootstrap(silent, verbose, name, directory, template="default", minimal=False, subcommand=(), dry_run=False, split_commands=False):
    if minimal:
        if template == "api":
            raise click.UsageError("--minimal cannot be combined with --template api.")
        template = "minimal"

    taken = {example.split()[0] for example in TEMPLATES[template]}
    for command in subcommand:
        if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", command):
            raise click.BadParameter("Use lowercase names such as build or dry-run.", param_hint="--subcommand")
        if command in taken:
            raise click.BadParameter(f"Command '{command}' already exists.", param_hint="--subcommand")
        taken.add(command)

    if not name.isascii() or not name.isidentifier() or keyword.iskeyword(name) or name.startswith("_") or name.endswith("_"):
        raise click.BadParameter("Use a Python package name such as my_tool.", param_hint="NAME")

    if name in ("click", "unittest", "tests") or (name == "requests" and template != "minimal"):
        raise click.BadParameter("Choose a name that does not shadow a project dependency.", param_hint="NAME")

    root = directory / name
    try:
        examples = create_project(root, name, template, subcommand, split_commands=split_commands, dry_run=dry_run)
        if dry_run:
            console.echo(f"Would create {template} project: {root}\n{indent(examples, '  ')}")
            return
    except FileExistsError as exc:
        raise click.ClickException(f"Project already exists: {root}") from exc
    except OSError as exc:
        raise click.ClickException(str(exc)) from exc

    instructions = f"Add commands in {name}/submodule/commands.py"
    if split_commands:
        instructions = f"Edit {name}/submodule/cmd_*.py and register new commands in {name}/submodule/commands.py"
    console.echo(
      f"""Created {template} project: {root}

Try it:
  cd {shlex.quote(str(root))}
  python -m pip install -e .
  python -m {name} --help
{indent(examples, "  ")}

{instructions}"""
    )
