import importlib.util
import inspect
import json
import logging
import os
import sys
from pathlib import Path

import click

from multitool import APP


def configure_root_logger(log_file):
    logging.basicConfig(
      handlers=[RollingLogHandler(log_file)],
      level=logging.WARNING,
      format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )


def touch(path):
    try:
        mkdir(os.path.split(path)[0])
        if not os.path.exists(path):
            with open(path, "x"):
                os.utime(path, None)
    except FileExistsError:
        logging.warning(f"{inspect.stack()[0][3]}; will ignore FileExistsError")


def mkdir(path):
    if not path:
        return
    if not os.path.exists(path):
        try:
            os.makedirs(path)
        except FileExistsError:
            logging.warning(f"{inspect.stack()[0][3]}; will ignore FileExistsError")


def for_each_file(dir, func, glob="**/*", args=(), kwargs=None):
    if kwargs is None:
        kwargs = {}
    results = []
    for path in Path(resolve_dir(dir)).glob(glob):
        result = func(str(path), *args, **kwargs)
        if result:
            results.append(result)
    return results


def resolve_dir(target_directory=None):
    if target_directory:
        if not os.path.exists(target_directory):
            os.makedirs(target_directory)
        return str(Path(target_directory).resolve())
    return os.getcwd()


def load_plugins(init_file, commands):
    try:
        spec = importlib.util.spec_from_file_location(
          "plugins_modules",
          init_file,
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)

        plugins = getattr(module, "__all__", [])

        for name in plugins:
            obj = getattr(module, name)

            if not isinstance(obj, (click.Command, click.Group)):
                continue

            existing = commands.get(name)
            conflict = name
            if existing is None:
                existing = next((cmd for cmd in commands.values() if cmd.name == obj.name), None)
                conflict = obj.name

            if existing is not None:
                raise RuntimeError(
                  f"""
Duplicate plugin command detected.

Command:
  {conflict}

Existing plugin:
  {existing.callback.__module__}

Conflicting plugin:
  {init_file}

Plugin command names must be unique across all installed repositories.

To resolve this:
  1. Delete one of the conflicting plugin repositories.
  2. If the repository was installed from a remote source, remove or comment
     out its entry in ~/.{APP}/plugins/config (or run
     `{APP} plugins configure`) before running
     `{APP} plugins update` again, otherwise it will be reinstalled.
  3. Run the command again.
  4. If another duplicate plugin error appears, repeat these steps until no
     duplicate plugin command errors remain.

Suggested command:
  rm -rf {Path(init_file).parent}
""".strip()
                )

            commands[name] = obj

    except ImportError:
        logging.warning("Failed to load plugin", exc_info=True)


def is_dir(d):
    return os.path.isdir(d)


def is_file(f):
    return os.path.isfile(f)


def read_file(file, type="text"):
    with open(file, "r") as f:
        return json.loads(f.read()) if type == "json" else f.read()


def _append_log(file, data, size_kb):
    limit = max(0, int(size_kb * 1024))
    with open(file, "r+b") as stream:
        size = stream.seek(0, os.SEEK_END)
        if size + len(data) <= limit:
            stream.write(data)
            return

        # One extra byte tells us whether the retained suffix starts on a line boundary.
        if len(data) > limit:
            tail = data[-limit - 1:]
        else:
            stream.seek(size + len(data) - limit - 1)
            tail = stream.read() + data
        boundary = tail.find(b"\n", 0, limit)
        if boundary >= 0:
            tail = tail[boundary + 1:]
        else:
            # A single oversized line: keep its end without splitting a UTF-8 character.
            tail = tail[1:].lstrip(bytes(range(128, 192)))
        stream.seek(0)
        stream.write(tail)
        stream.truncate()


def remove_if_large(file, size_kb=100):
    if os.path.getsize(file) > size_kb * 1024:
        _append_log(file, b"", size_kb)


class RollingLogHandler(logging.Handler):

    def __init__(self, file, size_kb=1000):
        super().__init__()
        self.file = os.path.abspath(file)
        self.size_kb = size_kb
        touch(file)
        remove_if_large(file, size_kb)

    def emit(self, record):
        try:
            data = (self.format(record) + "\n").encode("utf-8", errors="backslashreplace")
            _append_log(self.file, data, self.size_kb)
        except Exception:
            self.handleError(record)


def show_message(msg):
    print(msg)
