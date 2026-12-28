import configparser
import os
import shutil
import stat
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from urllib.parse import urlparse

import click
from click_option_group import MutuallyExclusiveOptionGroup, optgroup
from packaging.requirements import Requirement

from multitool import (APP, MULTITOOL_PLUGINS_CONFIG_FILE, MULTITOOL_PLUGINS_DIRECTORY, MULTITOOL_PLUGINS_INIT_FILE, console)
from multitool.plugins.templates import TEMPLATES, create_plugin
from multitool.silent import common_silent_options
from multitool.utils import (for_each_file, is_dir, is_file, mkdir, read_file, touch)
from multitool.verbose import common_verbose_options

try:
    from git import Repo

    HAS_GIT = True
    HELP = "Manage plugin repositories."
except ImportError:
    HAS_GIT = False
    HELP = "Manage plugin repositories. Git is required."


def require_git():
    if not HAS_GIT:
        sys.exit(0)


def init():
    mkdir(MULTITOOL_PLUGINS_DIRECTORY)
    touch(MULTITOOL_PLUGINS_INIT_FILE)
    touch(MULTITOOL_PLUGINS_CONFIG_FILE)


def read_config(section="sources"):
    cfg = configparser.ConfigParser(allow_no_value=True)
    cfg.read(MULTITOOL_PLUGINS_CONFIG_FILE)
    return dict(cfg._sections.get(section, {}))


def write_config(data, section="sources"):
    cfg = configparser.ConfigParser(allow_no_value=True)
    cfg.read(MULTITOOL_PLUGINS_CONFIG_FILE)
    cfg[section] = data

    with open(MULTITOOL_PLUGINS_CONFIG_FILE, "w") as f:
        cfg.write(f)


def normalize_git_url(url):
    return url.removesuffix(".git").rstrip("/")


def source_key_from_url(url):
    """
    https://github.com/user/my-plugin.git -> my-plugin
    git@github.com:user/my-plugin.git     -> my-plugin
    """

    url = normalize_git_url(url)

    if url.startswith("git@"):
        path = url.split(":", 1)[1]
    else:
        path = urlparse(url).path

    return Path(path).name


def clone():
    init()
    for name, uri in read_config().items():
        dest = Path(MULTITOOL_PLUGINS_DIRECTORY) / name
        if is_dir(dest):
            continue

        console.echo(f"Installing {name}... ", end="", flush=True)
        try:
            Repo.clone_from(uri, dest)
            console.echo("Done")
        except Exception as e:
            console.echo(e)


def pip_command():
    if sys.executable:
        return [sys.executable, "-m", "pip"]

    if shutil.which("pip"):
        return ["pip"]

    if shutil.which("pip3"):
        return ["pip3"]

    return None


def package_installed(package):
    try:
        version(package)
        return True
    except PackageNotFoundError:
        return False


def parse_requires(info):
    requires = info.get("Requires")

    if not requires:
        return []

    if isinstance(requires, str):
        return requires.split()

    if isinstance(requires, (list, tuple, set)):
        return [str(r).strip() for r in requires if str(r).strip()]

    return []


def package_status(requirement):
    req = Requirement(requirement)

    try:
        installed = version(req.name)
    except PackageNotFoundError:
        return req, None, False

    return req, installed, req.specifier.contains(installed, prereleases=True)


def install_plugin_dependencies(name=None):
    cmd = pip_command()

    if cmd is None:
        console.echo("Unable to locate pip.")
        return

    required = set()

    def add_dependencies(plugin_name):
        info = plugin_info(plugin_name)

        if info:
            required.update(parse_requires(info))

    if name:
        path = Path(MULTITOOL_PLUGINS_DIRECTORY) / name

        if not is_dir(path):
            console.echo(f'Plugin "{name}" not found.')
            sys.exit(1)

        add_dependencies(name)

    else:

        def fn(path):
            if is_dir(path):
                add_dependencies(Path(path).stem)

        for_each_file(
          MULTITOOL_PLUGINS_DIRECTORY,
          fn,
          glob="[!.][!__]*",
        )

    failed = []

    for requirement in sorted(required):
        req, installed, satisfied = package_status(requirement)

        if satisfied:
            console.echo(f"Checked {req.name} ({requirement})... "
                         f"{installed} installed")
            continue

        if installed is None:
            console.echo(
              f"Installing {requirement}... ",
              end="",
              flush=True,
            )
        else:
            console.echo(
              f"Updating {req.name} ({installed} -> {requirement})... ",
              end="",
              flush=True,
            )

        result = subprocess.run(
          cmd + ["install", requirement],
          stdout=subprocess.DEVNULL,
          stderr=subprocess.DEVNULL,
        )

        if result.returncode == 0:
            console.echo("Done")
        else:
            console.echo("Failed")
            failed.append(requirement)

    if failed:
        console.echo()
        console.echo("The following dependencies could not be installed automatically:")

        for requirement in failed:
            console.echo(f"  {requirement}")

        console.echo()
        console.echo("Try installing them manually:")
        console.echo(f"  {' '.join(cmd)} install {' '.join(failed)}")


def update_repos(name=None):

    def update_repo(path):
        plugin_name = Path(path).stem

        console.echo(f"Updating {plugin_name}... ", end="", flush=True)

        try:
            repo = Repo(path)

            if repo.bare:
                console.echo("Skipped Git pull (bare repository)")
                return

            if not repo.remotes:
                console.echo("Skipped Git pull (Git repository has no remote)")
                return

            repo.remotes["origin"].pull()
            console.echo("Done")

        except Exception:
            console.echo("Skipped Git pull (not a Git repository)")

    if name:
        path = Path(MULTITOOL_PLUGINS_DIRECTORY) / name

        if not is_dir(path):
            console.echo(f'Plugin "{name}" not found.')
            sys.exit(1)

        update_repo(path)
        return

    def fn(path):
        if is_dir(path):
            update_repo(path)

    for_each_file(
      MULTITOOL_PLUGINS_DIRECTORY,
      fn,
      glob="[!.][!__]*",
    )


def _chmod(func, p, _):
    os.chmod(p, stat.S_IRWXU)
    func(p)


def delete_directory(path):
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_chmod)
    else:
        shutil.rmtree(path, onerror=_chmod)


def prune_repos(yes=False):
    sources = read_config()
    targets = []
    root = Path(MULTITOOL_PLUGINS_DIRECTORY).resolve()
    for folder in sorted(root.glob("[!.][!__]*")):
        if folder.name in sources or not folder.is_dir() or folder.is_symlink():
            continue
        if folder.resolve() != folder:
            continue
        if not (folder / ".git").exists():
            console.echo(f"Skipping {folder.name}: local plugin directory without Git metadata.")
            console.echo(f"Use `{APP} plugins delete {folder.name}` to delete it.")
            continue
        targets.append(folder)

    if not targets:
        console.echo("Nothing to prune.")
        return

    if not yes:
        click.echo("Pruning will permanently delete these unconfigured Git repositories:")
        for folder in targets:
            click.echo(f"  {folder}")
        click.confirm("All files, including uncommitted changes, will be lost. Continue?", abort=True)

    for folder in targets:
        console.echo(f"Removing {folder.name}... ", end="", flush=True)
        try:
            delete_directory(folder)
            console.echo("Done")
        except Exception as e:
            console.echo(e)


def plugin_info(name):
    f = Path(MULTITOOL_PLUGINS_DIRECTORY) / name / f"{APP}-info.json"

    if not is_file(f):
        return None

    return read_file(f, type="json")


def print_commit(name):
    repo = Repo(Path(MULTITOOL_PLUGINS_DIRECTORY) / name)
    console.echo(repo.git.log("--pretty=format:%h - %s (%cr) <%an>", "-1"))


@click.group(help=HELP)
def plugins():
    pass


@plugins.command(help="Edit the plugin source configuration.")
@common_silent_options
@common_verbose_options
@click.option("-a/-A", "--apply-changes/--no-apply-changes", default=False)
@click.option("-y", "--yes", is_flag=True, help="Skip the prune confirmation when applying changes.")
def configure(silent, verbose, apply_changes, yes):
    require_git()
    init()

    click.edit(filename=MULTITOOL_PLUGINS_CONFIG_FILE)

    if apply_changes:
        clone()
        prune_repos(yes=yes)
    else:
        console.echo(f"\nRun `{APP} plugins update` to apply changes.\n")


@plugins.command(help="Add a plugin source.")
@common_silent_options
@common_verbose_options
@click.argument("url")
@click.option(
  "-k",
  "--key",
  help="Plugin source name. Defaults to the repository name.",
)
def add(silent, verbose, url, key):
    init()

    sources = read_config()

    key = key or source_key_from_url(url)

    normalized = normalize_git_url(url)

    for existing_key, existing_url in sources.items():
        if normalize_git_url(existing_url) == normalized:
            console.echo(f'Source "{existing_key}" already uses "{existing_url}".')
            sys.exit(1)

    if key in sources:
        console.echo(f'Source "{key}" already exists.')
        sys.exit(1)

    sources[key] = url
    write_config(sources)

    console.echo(f'Added "{key}" -> {url}')
    console.echo(f"Run `{APP} plugins update` to apply changes.")


def source_key(sources, source):
    if source in sources:
        return source
    normalized = normalize_git_url(source)
    matches = [key for key, url in sources.items() if url and normalize_git_url(url) == normalized]
    if len(matches) > 1:
        raise click.ClickException("Multiple sources match this URL. Specify a source key.")
    return matches[0] if matches else None


@plugins.command(help="Remove a plugin source without deleting its files.")
@common_silent_options
@common_verbose_options
@click.argument("source")
def remove(silent, verbose, source):
    init()
    sources = read_config()
    key = source_key(sources, source)
    if key is None:
        console.echo(f'Plugin source "{source}" not found.')
        sys.exit(1)

    del sources[key]
    write_config(sources)
    console.echo(f'Removed "{key}".')
    console.echo(f"Run `{APP} plugins prune` to review all unconfigured Git plugin repositories before deleting them.")


@plugins.command()
@common_silent_options
@common_verbose_options
@click.argument("target", metavar="NAME_OR_SOURCE")
@click.option("-y", "--yes", is_flag=True, help="Skip the deletion confirmation.")
def delete(silent, verbose, target, yes):
    """Delete one plugin directory and its source by directory name, source key or URL."""
    sources = read_config()
    key = source_key(sources, target)
    name = key if key is not None else target
    root = Path(MULTITOOL_PLUGINS_DIRECTORY).resolve()
    if not name or name in (".", "..", "__pycache__") or any(c in name for c in "/\\:"):
        raise click.ClickException("Expected a plugin directory name or a configured source.")

    folder = root / name
    if folder.is_symlink() or folder.resolve() != folder:
        raise click.ClickException(f"Refusing to delete a linked directory: {folder}")

    installed = folder.exists()
    actions = []
    if installed:
        markers = ("__init__.py", f"{APP}-info.json", ".git")
        if not folder.is_dir() or not any((folder / marker).exists() for marker in markers):
            raise click.ClickException(f"Unrecognized plugin directory: {folder}")
        actions.append(f"Delete directory and all contents: {folder}")
    if key is not None:
        actions.append(f"Remove configured source: {key}")
    if not actions:
        raise click.ClickException(f'Plugin "{target}" not found.')
    if not yes:
        click.confirm("\n".join(actions) + "\nContinue?", abort=True)

    try:
        if installed:
            delete_directory(folder)
            console.echo(f"Deleted {folder}.")
        if key is not None:
            del sources[key]
            write_config(sources)
            console.echo(f'Removed source "{key}".')
    except OSError as error:
        raise click.ClickException(str(error)) from error


@plugins.command(help="Install, update, and synchronize plugins with the configured sources.")
@common_silent_options
@common_verbose_options
@click.option("-n", "--name")
def update(silent, verbose, name):
    require_git()
    clone()
    console.echo("Updating plugins")
    console.echo("----------------")
    update_repos(name)
    console.echo()
    console.echo("Checking Python package dependencies")
    console.echo("------------------------------------")
    install_plugin_dependencies(name)


@plugins.command(help="Show configured plugins or plugin information.")
@common_silent_options
@common_verbose_options
@click.option("-n", "--name")
@optgroup.group("Filter options", cls=MutuallyExclusiveOptionGroup)
@optgroup.option("--show-commit-only/--no-show-commit-only", default=False)
@optgroup.option("--show-dependencies-only/--no-show-dependencies-only", default=False)
def show(silent, verbose, name, show_commit_only, show_dependencies_only):
    sources = read_config()

    if not name:
        for k, v in sources.items():
            console.echo(f"{k}: {v}")

        plugins = []

        def fn(p):
            if is_dir(p):
                plugins.append(Path(p).stem)

        for_each_file(
          MULTITOOL_PLUGINS_DIRECTORY,
          fn,
          glob="[!.][!__]*",
        )

        unmanaged = set(plugins) - set(sources)

        if unmanaged:
            console.echo()
            console.echo("Note:")
            console.echo("The following local plugins are not configured as sources:")
            for plugin in sorted(unmanaged):
                console.echo(f"  {plugin}")

            console.echo()
            console.echo("These plugins will remain installed locally but will not "
                         "be updated or removed by the plugin manager.")

        return

    info = plugin_info(name)

    if not info:
        console.echo(f'Plugin "{name}" not found.')
        return

    if show_commit_only:
        require_git()
        print_commit(name)
        return

    if show_dependencies_only:
        if info.get("Requires"):
            console.echo(info["Requires"])
        return

    for k, v in info.items():
        console.echo(f"{k}: {v}")


@plugins.command(help="Review and permanently delete unconfigured Git plugin repositories.")
@common_silent_options
@common_verbose_options
@click.option("-y", "--yes", is_flag=True, help="Skip the prune confirmation.")
def prune(silent, verbose, yes):
    require_git()
    prune_repos(yes=yes)


@plugins.command(help="Create a new plugin project.")
@common_silent_options
@common_verbose_options
@click.argument("name")
@click.option(
  "--requires-format",
  type=click.Choice(["array", "string"], case_sensitive=False),
  default="string",
  show_default=True,
  help="Format to use for the Requires field.",
)
@click.option(
  "--template",
  type=click.Choice(list(TEMPLATES)),
  default="default",
  show_default=True,
  help="Choose a plugin template. Modern demonstrates Python 3.6 through 3.15 and requires 3.15+."
)
def new(silent, verbose, name, requires_format, template="default"):
    init()

    if not name.isidentifier():
        console.echo(f'Invalid plugin name "{name}".')
        sys.exit(1)

    root = Path(MULTITOOL_PLUGINS_DIRECTORY) / name

    if root.exists():
        console.echo(f'Plugin "{name}" already exists.')
        sys.exit(1)

    module, examples = create_plugin(root, name, template, requires_format)
    prefix = f"{APP} run {name.replace('_', '-')}"
    try_it = "\n".join(f"  {prefix} {example}" for example in examples)
    if template == "modern":
        console.echo("The modern plugin requires Python 3.15 or newer. See README.md for all examples.")

    console.echo(
      f"""\
Created plugin "{name}" at:
  {root}

Generated module:
  {module}.py

Try it:
  {prefix} --help
{try_it}

Next steps:
  • Add commands to:
      {module}.py

  • To transfer this plugin, copy the entire "{name}" directory
    into ~/.{APP}/plugins/ on the destination system.

  • To distribute this plugin, initialize a Git repository in "{name}",
    commit your changes and push to a Git server.

Install on another system:
  Replace YOUR_USER with your GitHub username or use your own HTTPS or SSH URL.
    {APP} plugins add https://github.com/YOUR_USER/{name}.git
    {APP} plugins update

Removal options (choose one):
  Delete the plugin directory and its configured source:
    {APP} plugins delete {name.lower()}

  Remove only the source and keep the local files:
    {APP} plugins remove {name.lower()}

Manual configuration:
  To edit sources directly instead of using add or remove, run:
    {APP} plugins configure

  Example entry:
    [sources]
    {name.lower()} = https://github.com/YOUR_USER/{name}.git
"""
    )
