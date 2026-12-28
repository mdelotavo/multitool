import json
import uuid
from pathlib import Path

from multitool import APP

DEFAULT = '''@plugin.command()
@click.argument(
    "message",
)
@click.option(
    "--count",
    "-c",
    type=int,
    default=1,
    show_default=True,
    help="Number of times to print the message.",
)
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["text", "json"]),
    default="text",
    show_default=True,
    help="Output format.",
)
@click.option(
    "--verbose",
    "-v",
    count=True,
    help="Include the verbosity count in the result (-v = 1, -vv = 2).",
)
@click.option(
    "--enabled/--disabled",
    default=True,
    help="Enable or disable the operation.",
)
@click.option(
    "--tag",
    "-t",
    multiple=True,
    help="Specify multiple tags.",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    help="Optional output file.",
)
@click.argument(
    "input_file",
    required=False,
    type=click.File("r"),
)
def hello(
    message,
    count,
    output_format,
    verbose,
    enabled,
    tag,
    output,
    input_file,
):
    """Example command showing common Click arguments and options."""

    result = {
        "message": message,
        "count": count,
        "format": output_format,
        "verbose": verbose,
        "enabled": enabled,
        "tags": tag,
        "output": output,
        "input": input_file.name if input_file else None,
    }

    if output_format == "json":
        import json
        result = json.dumps(result, indent=2)

    else:
        result = str(result)

    if output:
        with open(output, "w") as f:
            f.write(result)
    else:
        click.echo(result)
'''

MINIMAL = '''@plugin.command()
@click.argument("name")
def greet(name):
    """Greet someone by name."""
    click.echo(f"Hello, {name}!")
'''

API = '''@plugin.command()
@click.argument("url")
def fetch(url):
    """Fetch a JSON document from URL."""
    import json
    import requests

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        click.echo(json.dumps(response.json(), indent=2))
    except (requests.RequestException, ValueError) as error:
        raise click.ClickException(str(error)) from error
'''

MODERN_EXAMPLES = [
  ("3.6", "Format percentages with f-strings.", "progress 3 4"),
  ("3.7", "Model events with a dataclass, cached_property (3.8) and Self (3.11).", 'summary "api:ok web:ok api:error"'),
  ("3.8", "Use the walrus operator in a generator. Try --debug for debug f-strings.", "logs svc-api.log:error api:error web:ok"),
  ("3.9", "Convert UTC timestamps with zoneinfo. Try Europe/London if tzdata is installed.", "local-time UTC"),
  ("3.10", "Compare consecutive readings with pairwise and strict zip.", "deltas a,b,c 4,7,6"),
  ("3.10", "Match HTTP status codes with patterns and guards.", "route 503"),
  ("3.11", "Parse TOML and validate a setting with StrEnum.", 'config \'environment = "staging"\''),
  ("3.11", "Handle concurrent failures with TaskGroup and except*.", """validate '{}' '[]'"""),
  ("3.12", "Use generic types and itertools.batched to group requests. Try --strict (3.13).", "batch a b c"),
  ("3.13", "Use copy.replace on a frozen, slotted dataclass.", "override production"),
  ("3.14", "Escape user input in an HTML t-string.", 'html "Tom & Ana"'),
  ("3.14", "Copy a temporary snapshot with Path.copy and uuid7.", "snapshot hello"),
  ("3.15", "Merge settings (3.9) without changing a frozendict.", "defaults --timeout 10"),
  ("3.15", "Unpack groups in a comprehension.", "labels red,blue blue,green"),
  ("3.15", "Distinguish an absent key from false or null with sentinel.", '''lookup '{"enabled":false}' enabled'''),
]


def modern_guide(name):
    sections = [f"# {name}", "Requires Python 3.15 or newer. Follow the links for release notes. Run each command with --help for options."]
    for version, description, example in MODERN_EXAMPLES:
        url = f"https://docs.python.org/{version}/whatsnew/{version}.html"
        sections.append(
          f"## [Python {version}]({url})\n\n{description}\n\n"
          f"```bash\n{APP} run {name.replace('_', '-')} {example}\n```"
        )
    return "\n\n".join(sections) + "\n"


TEMPLATES = {
  "default": (DEFAULT, ['hello "Hello, World!" --format json'], []),
  "modern": (None, [example for _, _, example in MODERN_EXAMPLES], []),
  "minimal": (MINIMAL, ["greet Ada"], []),
  "api": (API, ["fetch https://api.github.com/repos/python/cpython"], ["requests>=2.32.5"]),
}


def create_plugin(root, name, template, requires_format):
    module = f"plugin_{uuid.uuid4().hex}"
    commands, examples, extra_requirements = TEMPLATES[template]
    requirements = ["click>=8.1.3", "click-aliases>=1.0.1", "click-option-group>=0.5.5", "GitPython>=3.1.30"]
    requirements.extend(extra_requirements)
    info = {
      "Homepage": "",
      "Requires": requirements if requires_format == "array" else " ".join(requirements),
      "Maintainer": "",
      "Description-en": "",
    }
    if template == "modern":
        info["Requires-Python"] = ">=3.15"
        template_path = Path(__file__).with_name("modern.py.tmpl")
        source = template_path.read_text(encoding="utf-8").replace("PLUGIN_NAME", name.replace("_", "-"))
        # Older interpreters must never parse the newer syntax during plugin discovery.
        init = f'''import sys

plugins = ["{name}"]
__all__ = plugins

if sys.version_info >= (3, 15):
    from .{module} import plugin as {name}
else:
    import click

    @click.command(name="{name.replace('_', '-')}", context_settings=dict(allow_extra_args=True, ignore_unknown_options=True))
    def {name}():
        """Requires Python 3.15 or newer."""
        raise click.ClickException("This plugin requires Python 3.15 or newer.")
'''
    else:
        source = f'''import click


@click.group(name="{name.replace('_', '-')}")
def plugin():
    """Example Click plugin template."""
    pass


{commands}'''
        init = f'''plugins = ["{name}"]
__all__ = plugins

from .{module} import plugin as {name}
'''
    root.mkdir(parents=True)
    (root / "__init__.py").write_text(init, encoding="utf-8")
    (root / f"{module}.py").write_text(source, encoding="utf-8")
    (root / f"{APP}-info.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    readme = modern_guide(name) if template == "modern" else ""
    (root / "README.md").write_text(readme, encoding="utf-8")
    (root / "LICENSE").touch()
    return module, examples
