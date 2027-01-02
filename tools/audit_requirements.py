"""Check exact versions for CI auditing, including all platform-specific pins."""
import subprocess
import sys
import tempfile
import tomllib
from collections import defaultdict
from itertools import zip_longest
from pathlib import Path

from packaging.requirements import Requirement


def audit_pins(root):
    metadata = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    project = metadata["project"]
    requirements = [
        *metadata["build-system"]["requires"],
        *project["dependencies"],
        *project["optional-dependencies"]["test"],
    ]
    for line in (root / "constraints.txt").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            requirements.append(line)
    for value in requirements:
        requirement = Requirement(value)
        (specifier,) = requirement.specifier
        if specifier.operator not in (">=", "=="):
            raise ValueError(f"Expected a minimum or exact version for {value}")
        yield requirement.name.lower(), specifier.version


def main():
    versions = defaultdict(set)
    for name, version in audit_pins(Path(__file__).resolve().parents[1]):
        versions[name].add(version)

    # pip-audit accepts only one version of a package per invocation.
    groups = [[f"{name}=={v}" for v in sorted(values)] for name, values in versions.items()]
    failed = False
    for group in zip_longest(*groups):
        pins = [pin for pin in group if pin]
        print(f"Auditing {len(pins)} package versions", flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "requirements.txt"
            path.write_text("\n".join(pins) + "\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "pip_audit", "--strict", "--no-deps", "--disable-pip", "-r", str(path)]
            )
        failed |= result.returncode != 0
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
