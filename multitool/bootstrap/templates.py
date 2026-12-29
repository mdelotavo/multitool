"""Standalone Click project templates for multitool bootstrap."""

PROJECT = '''[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "{app}"
version = "0.1.0"
description = "A Python package."
readme = "README.md"
requires-python = ">=3.10"
dependencies = [
    "click>=8.1",
{extra}]

[project.scripts]
{app} = "{app}.__main__:main"

[tool.setuptools.packages.find]
where = ["."]
namespaces = false
'''

INIT = '''"""{app} package."""

__version__ = "0.1.0"
'''

MAIN = '''"""Command-line entry point for {app}."""

from .submodule.commands import cli


def main() -> None:
    """Run the command-line interface."""
    cli()


if __name__ == "__main__":
    main()
'''

SUBMODULE = '''"""Submodule package for {app}."""
'''

CLI = '''"""CLI commands for {app}."""

import click

from .. import __version__
{imports}

@click.group()
@click.version_option(__version__, prog_name="{app}")
def cli() -> None:
    """Command-line interface for {app}."""


'''

HELLO = '''@cli.command()
def hello() -> None:
    """Run a simple example command."""
    click.echo("Hello from {app}!")


'''

GREET = '''@cli.command()
@click.argument("name")
def greet(name: str) -> None:
    """Greet NAME."""
    click.echo(greeting(name))


'''

API_GET = '''@cli.command()
@click.option(
    "--insecure",
    is_flag=True,
    help="Disable SSL certificate verification.",
)
def api_get(insecure: bool) -> None:
    """Example GET request against a REST API."""
    try:
        data = get_json(
            "https://jsonplaceholder.typicode.com/todos/1",
            verify_ssl=not insecure,
        )

        click.echo(data)

    except RequestError as exc:
        raise click.ClickException(str(exc)) from exc


'''

API_POST = '''@cli.command()
@click.option(
    "--insecure",
    is_flag=True,
    help="Disable SSL certificate verification.",
)
def api_post(insecure: bool) -> None:
    """Example POST request against a REST API."""

    payload = {
        "title": "Example",
        "body": "Created by {app}.",
        "userId": 1,
    }

    try:
        response = post(
            "https://jsonplaceholder.typicode.com/posts",
            json=payload,
            verify_ssl=not insecure,
        )

        click.echo(response.json())

    except RequestError as exc:
        raise click.ClickException(str(exc)) from exc


'''

REST_EXAMPLES = '''@cli.command()
def rest_examples() -> None:
    """Show REST API usage examples."""

    click.echo(
        """
REST API examples
=================

GET
---

from {app}.request import get

response = get(
    "https://jsonplaceholder.typicode.com/todos/1"
)

print(response.json())


GET JSON
--------

from {app}.request import get_json

todo = get_json(
    "https://jsonplaceholder.typicode.com/todos/1"
)

print(todo)


GET with query parameters
-------------------------

from {app}.request import get_json

users = get_json(
    "https://jsonplaceholder.typicode.com/users",
    params={"id": 1},
)

print(users)


POST
----

from {app}.request import post

response = post(
    "https://jsonplaceholder.typicode.com/posts",
    json={
        "title": "Example",
        "body": "Hello from {app}",
        "userId": 1,
    },
)

print(response.json())


PUT
---

from {app}.request import put

response = put(
    "https://jsonplaceholder.typicode.com/posts/1",
    json={
        "id": 1,
        "title": "Updated title",
        "body": "Updated body",
        "userId": 1,
    },
)

print(response.json())


PATCH
------

from {app}.request import patch

response = patch(
    "https://jsonplaceholder.typicode.com/posts/1",
    json={
        "title": "Updated title",
    },
)

print(response.json())


DELETE
------

from {app}.request import delete

response = delete(
    "https://jsonplaceholder.typicode.com/posts/1"
)

print(response.status_code)


SSL verification
----------------

SSL verification is enabled by default:

response = get(
    "https://api.example.com",
    verify_ssl=True,
)

To disable SSL verification:

response = get(
    "https://localhost:8443",
    verify_ssl=False,
)


CLI commands
------------

{app} --help
{greetings}{app} api-get
{app} api-get --insecure
{app} api-post
{app} api-post --insecure
{app} rest-examples
"""
    )
'''

CONSOLE = '''"""Console output helpers."""

import click


def echo(message: str = "") -> None:
    """Print a normal message."""
    click.echo(message)


def info(message: str) -> None:
    """Print an informational message."""
    click.echo(f"INFO: {message}")


def success(message: str) -> None:
    """Print a success message."""
    click.echo(f"OK: {message}")


def warning(message: str) -> None:
    """Print a warning message."""
    click.echo(f"WARNING: {message}")


def error(message: str) -> None:
    """Print an error message to stderr."""
    click.echo(f"ERROR: {message}", err=True)
'''

UTILS = '''"""General-purpose utility functions."""

from pathlib import Path
from typing import Iterable


def greeting(name: str) -> str:
    """Build a greeting independently of the CLI."""
    return f"Hello, {name.strip()}!"


def ensure_directory(path: Path) -> Path:
    """Create a directory if it does not already exist."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def read_text(path: Path, encoding: str = "utf-8") -> str:
    """Read text from a file."""
    return path.read_text(encoding=encoding)


def write_text(
    path: Path,
    content: str,
    encoding: str = "utf-8",
) -> Path:
    """Write text to a file, creating parent directories when needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding=encoding)
    return path


def chunks(items: Iterable, size: int):
    """Yield an iterable in chunks of the requested size."""
    if size <= 0:
        raise ValueError("size must be greater than zero")

    chunk = []

    for item in items:
        chunk.append(item)

        if len(chunk) == size:
            yield chunk
            chunk = []

    if chunk:
        yield chunk
'''

EXCEPTIONS = '''"""Application-specific exceptions."""


class AppError(Exception):
    """Base exception for application errors."""


class ConfigurationError(AppError):
    """Raised when configuration is invalid."""


class ValidationError(AppError):
    """Raised when input validation fails."""


class RequestError(AppError):
    """Raised when an HTTP request fails."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        response=None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.response = response
'''

REQUEST = '''"""Generic helpers for making REST API requests."""

from typing import Any

import requests

from .exceptions import RequestError


DEFAULT_TIMEOUT = 30
DEFAULT_VERIFY_SSL = True


def request(
    method: str,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    data: Any = None,
    json: Any = None,
    headers: dict[str, str] | None = None,
    timeout: int | float = DEFAULT_TIMEOUT,
    verify_ssl: bool = DEFAULT_VERIFY_SSL,
    **kwargs: Any,
) -> requests.Response:
    """Make an HTTP request."""
    try:
        response = requests.request(
            method=method,
            url=url,
            params=params,
            data=data,
            json=json,
            headers=headers,
            timeout=timeout,
            verify=verify_ssl,
            **kwargs,
        )

        response.raise_for_status()

        return response

    except requests.RequestException as exc:
        status_code = None

        if exc.response is not None:
            status_code = exc.response.status_code

        raise RequestError(
            str(exc),
            status_code=status_code,
            response=exc.response,
        ) from exc


def get(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int | float = DEFAULT_TIMEOUT,
    verify_ssl: bool = DEFAULT_VERIFY_SSL,
    **kwargs: Any,
) -> requests.Response:
    """Make a GET request."""
    return request(
        "GET",
        url,
        params=params,
        headers=headers,
        timeout=timeout,
        verify_ssl=verify_ssl,
        **kwargs,
    )


def post(
    url: str,
    *,
    data: Any = None,
    json: Any = None,
    headers: dict[str, str] | None = None,
    timeout: int | float = DEFAULT_TIMEOUT,
    verify_ssl: bool = DEFAULT_VERIFY_SSL,
    **kwargs: Any,
) -> requests.Response:
    """Make a POST request."""
    return request(
        "POST",
        url,
        data=data,
        json=json,
        headers=headers,
        timeout=timeout,
        verify_ssl=verify_ssl,
        **kwargs,
    )


def put(
    url: str,
    *,
    data: Any = None,
    json: Any = None,
    headers: dict[str, str] | None = None,
    timeout: int | float = DEFAULT_TIMEOUT,
    verify_ssl: bool = DEFAULT_VERIFY_SSL,
    **kwargs: Any,
) -> requests.Response:
    """Make a PUT request."""
    return request(
        "PUT",
        url,
        data=data,
        json=json,
        headers=headers,
        timeout=timeout,
        verify_ssl=verify_ssl,
        **kwargs,
    )


def patch(
    url: str,
    *,
    data: Any = None,
    json: Any = None,
    headers: dict[str, str] | None = None,
    timeout: int | float = DEFAULT_TIMEOUT,
    verify_ssl: bool = DEFAULT_VERIFY_SSL,
    **kwargs: Any,
) -> requests.Response:
    """Make a PATCH request."""
    return request(
        "PATCH",
        url,
        data=data,
        json=json,
        headers=headers,
        timeout=timeout,
        verify_ssl=verify_ssl,
        **kwargs,
    )


def delete(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: int | float = DEFAULT_TIMEOUT,
    verify_ssl: bool = DEFAULT_VERIFY_SSL,
    **kwargs: Any,
) -> requests.Response:
    """Make a DELETE request."""
    return request(
        "DELETE",
        url,
        headers=headers,
        timeout=timeout,
        verify_ssl=verify_ssl,
        **kwargs,
    )


def get_json(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int | float = DEFAULT_TIMEOUT,
    verify_ssl: bool = DEFAULT_VERIFY_SSL,
    **kwargs: Any,
) -> Any:
    """Make a GET request and return decoded JSON."""
    response = get(
        url,
        params=params,
        headers=headers,
        timeout=timeout,
        verify_ssl=verify_ssl,
        **kwargs,
    )

    try:
        return response.json()
    except ValueError as exc:
        raise RequestError(
            "Response did not contain valid JSON.",
            status_code=response.status_code,
            response=response,
        ) from exc
'''

API_EXAMPLES = ("api-get", "api-post", "rest-examples")
TEMPLATES = {
  "default": ("hello", "greet Ada", *API_EXAMPLES),
  "minimal": (),
  "api": API_EXAMPLES,
}


STUB = '''@cli.command("{command}")
def cmd_{function}() -> None:
    """TODO: Implement {command}."""
    raise click.ClickException("{command} is not implemented yet.")


'''

TESTS = r'''import unittest
from unittest.mock import patch

from click.testing import CliRunner

from {app}.submodule.commands import cli


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.runner = CliRunner()

    @patch("{app}.submodule.commands.get_json")
    def test_api_get(self, get_json):
        # Replace the function where the command looks it up to avoid a live request.
        get_json.return_value = {"id": 1}
        result = self.runner.invoke(cli, ["api-get"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(result.output, "{'id': 1}\n")
        get_json.assert_called_once_with(
            "https://jsonplaceholder.typicode.com/todos/1", verify_ssl=True
        )
'''

GREET_TESTS = r'''
    def test_greeting_trims_spaces(self):
        from {app}.utils import greeting

        self.assertEqual(greeting("  Ada  "), "Hello, Ada!")

    def test_greet(self):
        result = self.runner.invoke(cli, ["greet", "Ada"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(result.output, "Hello, Ada!\n")

    def test_missing_name(self):
        result = self.runner.invoke(cli, ["greet"])
        self.assertEqual(result.exit_code, 2)
        self.assertIn("Missing argument", result.output)
'''

RUN_TESTS = "python -m unittest discover -s tests -v"


GITIGNORE = '''__pycache__/
*.py[cod]
.venv/
venv/
*.egg-info/
build/
dist/
.coverage
htmlcov/
.pytest_cache/
.env
'''


def create_project(root, name, template, subcommands=(), *, split_commands=False, dry_run=False):
    """Render the project once for both the file preview and actual generation."""
    if template == "minimal" and not subcommands:
        subcommands = ("run",)
    usage = [*TEMPLATES[template], *(f"{cmd} --help" for cmd in subcommands)]
    examples = "\n".join(f"python -m {name} {example}" for example in usage)
    files = {
      "__init__.py": INIT,
      "__main__.py": MAIN,
      "submodule/__init__.py": SUBMODULE,
    }
    extra = greetings = ""
    commands = {}
    if template == "default":
        files.update({"console.py": CONSOLE, "utils.py": UTILS})
        commands["hello"] = (HELLO, "")
        commands["greet"] = (GREET, "from ..utils import greeting\n")
        greetings = "{app} hello\n{app} greet Matthew\n"
    if template != "minimal":
        files.update({"exceptions.py": EXCEPTIONS, "request.py": REQUEST})
        extra = '    "requests>=2.31",\n'
        errors = "from ..exceptions import RequestError\n"
        commands["api_get"] = (API_GET, errors + "from ..request import get_json\n")
        commands["api_post"] = (API_POST, errors + "from ..request import post\n")
        commands["rest_examples"] = (REST_EXAMPLES.replace("{greetings}", greetings), "")

    for cmd in subcommands:
        function = cmd.replace("-", "_")
        commands[f"cmd_{function}"] = (STUB.format(command=cmd, function=function), "")

    if split_commands:
        imports = body = ""
        for function, (source, dependencies) in commands.items():
            module = function if function.startswith("cmd_") else f"cmd_{function}"
            standalone = source.replace("@cli.command(", "@click.command(")
            files[f"submodule/{module}.py"] = f"import click\n\n{dependencies}\n{standalone.rstrip()}\n"
            imports += f"from .{module} import {function}\n"
            body += f"cli.add_command({function})\n"
    else:
        imports = "".join(dict.fromkeys(line for _, deps in commands.values() for line in deps.splitlines(True)))
        body = "\n\n\n".join(source.rstrip() for source, _ in commands.values())
    files["submodule/commands.py"] = CLI.replace("{imports}", imports) + body.rstrip() + "\n"
    output = {f"{name}/{path}": source.replace("{app}", name) for path, source in files.items()}
    project = PROJECT.replace("{extra}", extra).replace("{app}", name)
    readme = f"""# {name}

Install and run with Python 3.10 or later.

```sh
python -m pip install -e .
python -m {name} --help
{examples}
```
"""

    readme += f"""
## Editing commands

The CLI group lives in `{name}/submodule/commands.py`.
"""
    if split_commands:
        readme += f"""Edit each command in `{name}/submodule/cmd_*.py`. Hyphens become underscores
in filenames. To add a command, define it with `@click.command()` in a new
module, import it in `commands.py` and register it with `cli.add_command(...)`.
"""
    else:
        readme += "Add functions decorated with `@cli.command()` in that file.\n"
    readme += "\nThe included `.gitignore` excludes virtual environments, caches, builds and `.env`.\n"
    if template != "minimal":
        tests = TESTS + (GREET_TESTS if template == "default" else "")
        if split_commands:
            tests = tests.replace("submodule.commands.get_json", "submodule.cmd_api_get.get_json")
        output["tests/test_cli.py"] = tests.replace("{app}", name)
        examples += f"\n{RUN_TESTS}"
        readme += f"""
## Testing

Run the tests from this directory with Python's built-in unittest runner.

```sh
{RUN_TESTS}
```

Add a `test_*` method to `CommandTests` in `tests/test_cli.py`. Pass the command
and its arguments as a list to `self.runner.invoke(cli, [...])`, then check
`result.exit_code` and `result.output`. The API test mocks the HTTP helper
so the suite works offline.
"""
    output.update({"pyproject.toml": project, "README.md": readme, ".gitignore": GITIGNORE})
    if dry_run:
        if root.exists():
            raise FileExistsError(root)
        return "\n".join(sorted(output))

    root.mkdir(parents=True)
    for relative, source in output.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
    return examples
