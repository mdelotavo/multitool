import keyword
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
  help="Generate a full example, a minimal greeting or an API client.",
)
@common_silent_options
@common_verbose_options
def bootstrap(silent, verbose, name, directory, template="default"):
    if not name.isascii() or not name.isidentifier() or keyword.iskeyword(name) or name.startswith("_") or name.endswith("_"):
        raise click.BadParameter("Use a Python package name such as my_tool.", param_hint="NAME")

    if name == "click" or (name == "requests" and template != "minimal"):
        raise click.BadParameter("Choose a name that does not shadow a project dependency.", param_hint="NAME")

    root = directory / name
    try:
        examples = create_project(root, name, template)
    except FileExistsError as exc:
        raise click.ClickException(f"Project already exists: {root}") from exc
    except OSError as exc:
        raise click.ClickException(str(exc)) from exc

    console.echo(
      f"""Created {template} project: {root}

Try it:
  cd {shlex.quote(str(root))}
  python -m pip install -e .
  python -m {name} --help
{indent(examples, "  ")}

Add commands in {name}/submodule/commands.py"""
    )
