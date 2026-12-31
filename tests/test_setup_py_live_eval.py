# -*- coding: utf-8 -*-
#
# This file is part of Requirements-Builder
# Copyright (C) 2015 CERN.
#
# Requirements-Builder is free software; you can redistribute it and/or
# modify it under the terms of the Revised BSD License; see LICENSE
# file for more details.
#
"""Tests for `requirements-builder` module."""

from os.path import abspath
from os.path import dirname
from os.path import join

import os
import subprocess
import sys

import pytest

from python_inspector.setup_py_live_eval import iter_requirements

REQ = abspath(join(dirname(__file__), "./data/requirements.devel.txt"))


@pytest.mark.parametrize(
    "setup_py",
    [
        abspath(join(dirname(__file__), "./data/setup.txt")),
        abspath(join(dirname(__file__), "./data/setup-qualifiedfct.txt")),
    ],
)
def test_iter_requirements_with_setup_py(setup_py):
    """Test requirements-builder."""
    # Min
    assert list(iter_requirements("min", [], setup_py)) == ["click==6.1.0", "mock==1.3.0"]

    # PyPI
    assert list(iter_requirements("pypi", [], setup_py)) == ["click>=6.1.0", "mock>=1.3.0"]

    # Dev
    assert list(iter_requirements("dev", [], setup_py)) == ["click>=6.1.0", "mock>=1.3.0"]


@pytest.mark.parametrize(
    "setup_py",
    [
        abspath(join(dirname(__file__), "./data/setup-distutils.txt")),
        abspath(join(dirname(__file__), "./data/setup-distutils-qualifiedfct.txt")),
        abspath(join(dirname(__file__), "./data/setup-distutils-asnames.txt")),
    ],
)
def test_iter_requirements_with_setup_py_noreqs(setup_py):
    """Test against setup.py files which import setup in different ways"""
    # Min
    assert list(iter_requirements("min", [], setup_py)) == []

    # PyPI
    assert list(iter_requirements("pypi", [], setup_py)) == []

    # Dev
    assert list(iter_requirements("dev", [], setup_py)) == []


def test_iter_requirements_with_distutils_fallback(tmp_path):
    """Test distutils setup.py execution using setuptools' vendored fallback."""
    setup_py = tmp_path / "setup.py"
    setup_py.write_text(
        "from distutils.core import setup\n"
        "setup(name='sample', version='1.0', "
        "install_requires=['demo>=1'])\n",
        encoding="utf-8",
    )

    src_dir = abspath(join(dirname(__file__), "../src"))

    code = f"""
import importlib.abc
import sys

sys.path.insert(0, {src_dir!r})

class BlockFirstDistutilsImport(importlib.abc.MetaPathFinder):
    blocked = False

    def find_spec(self, fullname, path=None, target=None):
        if fullname == "distutils" and not self.blocked:
            self.blocked = True
            raise ModuleNotFoundError("Blocked first distutils import")

sys.meta_path.insert(0, BlockFirstDistutilsImport())

from python_inspector.setup_py_live_eval import iter_requirements

result = list(iter_requirements("pypi", [], {str(setup_py)!r}))
assert result == ["demo>=1"], result
"""

    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr


def test_module_import_without_setuptools():
    """Test that the module imports without setuptools or distutils."""
    code = """
import importlib.abc
import sys

class BlockImports(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if (
            fullname == "setuptools"
            or fullname.startswith("setuptools.")
            or fullname == "distutils"
            or fullname.startswith("distutils.")
        ):
            raise ModuleNotFoundError("Blocked import: " + fullname)

sys.meta_path.insert(0, BlockImports())

import python_inspector.setup_py_live_eval
"""

    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr


def test_module_import_in_venv_without_setuptools(tmp_path):
    """Test importing the module in a fresh venv without setuptools."""
    venv_dir = tmp_path / "venv"

    subprocess.run(
        [sys.executable, "-m", "venv", str(venv_dir)],
        check=True,
        capture_output=True,
        text=True,
        timeout=180,
    )

    if os.name == "nt":
        python = venv_dir / "Scripts" / "python.exe"
    else:
        python = venv_dir / "bin" / "python"

    dependencies = [
        "mock>=3.0.5",
        "commoncode>=30.0.0",
        "packvers>=21.5",
        "pydantic>=2.10.0",
        "pydantic-settings>=2.8.0",
    ]

    subprocess.run(
        [str(python), "-m", "pip", "install", *dependencies],
        check=True,
        capture_output=True,
        text=True,
        timeout=180,
    )

    env = os.environ.copy()
    env["PYTHONPATH"] = abspath(join(dirname(__file__), "..", "src"))

    code = """
import importlib.util

assert importlib.util.find_spec("setuptools") is None

import python_inspector.setup_py_live_eval

print("Import successful without setuptools")
"""

    result = subprocess.run(
        [str(python), "-c", code],
        capture_output=True,
        text=True,
        env=env,
        timeout=180,
    )

    assert result.returncode == 0, result.stderr
    assert "Import successful without setuptools" in result.stdout
