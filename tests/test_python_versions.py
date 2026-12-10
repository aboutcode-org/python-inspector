# Copyright (c) nexB Inc. and others. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
# See https://aboutcode.org for more information about nexB OSS projects.

"""Offline regressions for compact and dotted target Python versions."""

import json

import pytest
from click.testing import CliRunner

from python_inspector.api import resolve_dependencies
from python_inspector.pylock_toml import validate_pylock_for_environment
from python_inspector.resolution import get_python_version_from_env_tag
from python_inspector.resolve_cli import resolve_dependencies as resolve_cli


@pytest.fixture
def empty_setup_py(tmp_path):
    setup_file = tmp_path / "setup.py"
    setup_file.write_text(
        "from setuptools import setup\n"
        'setup(name="empty-example", version="1.0", python_requires=">=3.10")\n',
        encoding="utf-8",
    )
    return setup_file


@pytest.mark.parametrize(
    "version, expected",
    [
        ("27", "2.7"),
        ("2.7", "2.7"),
        ("39", "3.9"),
        ("3.9", "3.9"),
        ("310", "3.10"),
        ("3.10", "3.10"),
        ("313", "3.13"),
        ("3.13", "3.13"),
        ("314", "3.14"),
        ("3.14", "3.14"),
    ],
)
def test_target_python_version_normalization(version, expected):
    assert get_python_version_from_env_tag(version) == expected


@pytest.mark.parametrize("version", ["310", "3.10", "313", "3.13", "314", "3.14"])
def test_setup_python_requires_accepts_both_version_forms(empty_setup_py, version):
    result = resolve_dependencies(
        setup_py_file=str(empty_setup_py), python_version=version, operating_system="linux"
    )

    assert result.resolution == []
    assert result.files[0]["path"] == str(empty_setup_py)


@pytest.mark.parametrize("version", ["313", "3.13"])
def test_cli_setup_python_requires_accepts_both_version_forms(empty_setup_py, tmp_path, version):
    output = tmp_path / "result.json"
    result = CliRunner().invoke(
        resolve_cli,
        [
            "--setup-py",
            str(empty_setup_py),
            "--python-version",
            version,
            "--operating-system",
            "linux",
            "--json",
            str(output),
        ],
    )

    assert result.exit_code == 0, result.output
    assert json.loads(output.read_text(encoding="utf-8"))["resolved_dependencies_graph"] == []


@pytest.mark.parametrize("version", ["313", "3.13"])
def test_pylock_python_requires_accepts_both_version_forms(version):
    validate_pylock_for_environment(
        {"requires-python": ">=3.10"}, python_version=version, operating_system="linux"
    )
