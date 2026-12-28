"""Build shim: copy discovery data (skills/prompts/schemas/domain-packs)
into the built package as sia/data/ so a pip-installed wheel exposes
the same skills/prompts/schemas as a source checkout. The canonical
copies stay at the repository root; this only stages them into the
build tree, never into the source tree."""
import os
import shutil

from setuptools import setup
from setuptools.command.build_py import build_py

_DATA_DIRS = ("skills", "prompts", "schemas", "domain-packs")


class BuildPy(build_py):
    def run(self):
        super().run()
        root = os.path.dirname(os.path.abspath(__file__))
        dest_root = os.path.join(self.build_lib, "sia", "data")
        for name in _DATA_DIRS:
            src = os.path.join(root, name)
            if not os.path.isdir(src):
                continue
            dest = os.path.join(dest_root, name)
            if os.path.exists(dest):
                shutil.rmtree(dest)
            shutil.copytree(
                src, dest,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


setup(cmdclass={"build_py": BuildPy})
