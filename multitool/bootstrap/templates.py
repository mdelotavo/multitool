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
    click.echo(f"Hello, {name}!")


'''

API_COMMANDS = '''@cli.command()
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


@cli.command()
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


@cli.command()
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
  "minimal": ("greet Ada",),
  "api": API_EXAMPLES,
}


def create_project(root, name, template):
    """Create a new package and return the commands shown in its README."""
    examples = "\n".join(f"python -m {name} {example}" for example in TEMPLATES[template])
    files = {
      "__init__.py": INIT,
      "__main__.py": MAIN,
      "submodule/__init__.py": SUBMODULE,
    }
    imports = extra = greetings = ""
    commands = []
    if template == "default":
        files.update({"console.py": CONSOLE, "utils.py": UTILS})
        commands.append(HELLO)
        greetings = "{app} hello\n{app} greet Matthew\n"
    if template != "api":
        commands.append(GREET)
    if template != "minimal":
        files.update({"exceptions.py": EXCEPTIONS, "request.py": REQUEST})
        imports = "from ..exceptions import RequestError\nfrom ..request import get_json, post\n"
        extra = '    "requests>=2.31",\n'
        commands.append(API_COMMANDS.replace("{greetings}", greetings))

    files["submodule/commands.py"] = CLI.replace("{imports}", imports) + "".join(commands).rstrip() + "\n"
    project = PROJECT.replace("{extra}", extra).replace("{app}", name)
    readme = f"""# {name}

Install and run with Python 3.10 or later.

```sh
python -m pip install -e .
python -m {name} --help
{examples}
```
"""

    root.mkdir(parents=True)
    (root / "pyproject.toml").write_text(project, encoding="utf-8")
    (root / "README.md").write_text(readme, encoding="utf-8")
    for relative, source in files.items():
        path = root / name / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source.replace("{app}", name), encoding="utf-8")
    return examples
