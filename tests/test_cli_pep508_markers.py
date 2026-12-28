#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright (c) nexB Inc. and others. All rights reserved.
# ScanCode is a trademark of nexB Inc.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://github.com/nexB/python-inspector for support or download.
# See https://aboutcode.org for more information about nexB OSS projects.
#

import os

import pytest
from commoncode.testcase import FileDrivenTesting
from test_cli import REGEN_TEST_FIXTURES
from test_cli import check_requirements_resolution

test_env = FileDrivenTesting()
test_env.test_data_dir = os.path.join(os.path.dirname(__file__), "data")

ZIPP_REQ = "zipp==3.8.0 ; {marker}"


def fixture_stem(*parts):
    raw = "-".join(str(part) for part in parts if part not in (None, "", []))
    safe = "".join(char if char.isalnum() else "-" for char in raw)
    while "--" in safe:
        safe = safe.replace("--", "-")
    return safe.strip("-").lower()


def check_marker_requirements(requirements_name, expected_name, extra_options):
    requirements_file = test_env.get_test_loc(requirements_name)
    expected_file = test_env.get_test_loc(expected_name, must_exist=False)
    check_requirements_resolution(
        requirements_file=requirements_file,
        expected_file=expected_file,
        extra_options=extra_options,
        regen=REGEN_TEST_FIXTURES,
    )


def zipp_requirements_name(marker):
    return os.path.join("pep508-cli", fixture_stem("zipp", marker) + "-requirements.txt")


def zipp_expected_name(marker, extra_options):
    return os.path.join(
        "pep508-cli",
        fixture_stem("zipp", marker, *extra_options) + "-expected.json",
    )


@pytest.mark.online
@pytest.mark.parametrize(
    "python_version, marker, kept",
    [
        ("310", 'python_full_version < "3.11"', True),
        ("3.10", 'python_full_version < "3.11"', True),
        ("39", 'python_full_version < "3.11"', True),
        ("311", 'python_full_version < "3.11"', False),
        ("312", 'python_full_version < "3.11"', False),
        ("310", 'python_version == "3.10"', True),
        ("3.10", 'python_version == "3.10"', True),
        ("311", 'python_version == "3.10"', False),
        ("310", 'python_full_version == "3.10.0"', True),
        ("311", 'python_full_version == "3.10.0"', False),
        ("310", 'implementation_version == "3.10.0"', True),
        ("38", 'implementation_version == "3.10.0"', False),
        ("310", 'python_version >= "3.8" and python_full_version < "3.11"', True),
        ("311", 'python_version >= "3.8" and python_full_version < "3.11"', False),
    ],
)
def test_cli_python_version_markers(python_version, marker, kept):
    extra_options = [
        "--python-version",
        python_version,
        "--operating-system",
        "linux",
    ]
    check_marker_requirements(
        requirements_name=zipp_requirements_name(marker),
        expected_name=zipp_expected_name(marker, extra_options),
        extra_options=extra_options,
    )


@pytest.mark.online
@pytest.mark.parametrize(
    "operating_system, marker, kept",
    [
        ("linux", 'sys_platform == "linux"', True),
        ("linux", 'sys_platform == "darwin"', False),
        ("linux", 'sys_platform == "win32"', False),
        ("linux", 'sys_platform == "macos"', False),
        ("linux", 'sys_platform == "windows"', False),
        ("macos", 'sys_platform == "darwin"', True),
        ("macos", 'sys_platform == "linux"', False),
        ("macos", 'sys_platform == "win32"', False),
        ("windows", 'sys_platform == "win32"', True),
        ("windows", 'sys_platform == "linux"', False),
        ("windows", 'sys_platform == "darwin"', False),
        ("linux", 'os_name == "posix"', True),
        ("linux", 'os_name == "nt"', False),
        ("macos", 'os_name == "posix"', True),
        ("macos", 'os_name == "nt"', False),
        ("windows", 'os_name == "nt"', True),
        ("windows", 'os_name == "posix"', False),
        ("linux", 'platform_system == "Linux"', True),
        ("linux", 'platform_system == "Darwin"', False),
        ("macos", 'platform_system == "Darwin"', True),
        ("macos", 'platform_system == "Linux"', False),
        ("macos", 'platform_system == "Macos"', False),
        ("windows", 'platform_system == "Windows"', True),
        ("windows", 'platform_system == "Linux"', False),
        ("linux", 'sys_platform == "linux" and os_name == "posix"', True),
        ("macos", 'sys_platform == "darwin" and platform_system == "Darwin"', True),
        ("windows", 'sys_platform == "win32" and os_name == "nt"', True),
        ("windows", 'sys_platform == "win32" and os_name == "posix"', False),
    ],
)
def test_cli_operating_system_markers(operating_system, marker, kept):
    extra_options = [
        "--python-version",
        "38",
        "--operating-system",
        operating_system,
    ]
    check_marker_requirements(
        requirements_name=zipp_requirements_name(marker),
        expected_name=zipp_expected_name(marker, extra_options),
        extra_options=extra_options,
    )


@pytest.mark.online
@pytest.mark.parametrize(
    "extra_options, marker, kept",
    [
        ([], 'platform_machine == "x86_64"', True),
        ([], 'platform_machine == "aarch64"', False),
        ([], 'platform_release == "5.4.0"', True),
        ([], 'platform_release == "6.8.0"', False),
        ([], 'platform_version == "#1 SMP"', True),
        ([], 'platform_version == "#1 Ubuntu"', False),
        (
            ["--platform-machine", "aarch64"],
            'platform_machine == "aarch64"',
            True,
        ),
        (
            ["--platform-machine", "aarch64"],
            'platform_machine == "x86_64"',
            False,
        ),
        (
            ["--platform-machine", "AMD64"],
            'platform_machine == "AMD64"',
            True,
        ),
        (
            ["--platform-release", "6.8.0"],
            'platform_release == "6.8.0"',
            True,
        ),
        (
            ["--platform-release", "6.8.0"],
            'platform_release == "5.4.0"',
            False,
        ),
        (
            ["--platform-version", "#1 Ubuntu"],
            'platform_version == "#1 Ubuntu"',
            True,
        ),
        (
            ["--platform-version", "#1 Ubuntu"],
            'platform_version == "#1 SMP"',
            False,
        ),
        (
            ["--platform-machine", "aarch64", "--platform-release", "6.8.0"],
            'platform_machine == "aarch64" and platform_release == "6.8.0"',
            True,
        ),
        (
            ["--platform-machine", "aarch64", "--platform-release", "6.8.0"],
            'platform_machine == "x86_64" and platform_release == "6.8.0"',
            False,
        ),
        (
            ["--platform-machine", "aarch64", "--platform-version", "#1 Ubuntu"],
            'platform_machine == "aarch64" and platform_version == "#1 Ubuntu"',
            True,
        ),
        (
            [
                "--platform-machine",
                "ppc64le",
                "--platform-release",
                "4.18.0",
                "--platform-version",
                "#1 SMP custom",
            ],
            'platform_machine == "ppc64le" and platform_release == "4.18.0" '
            'and platform_version == "#1 SMP custom"',
            True,
        ),
        (
            [
                "--platform-machine",
                "ppc64le",
                "--platform-release",
                "4.18.0",
                "--platform-version",
                "#1 SMP custom",
            ],
            'platform_machine == "x86_64" and platform_release == "5.4.0" '
            'and platform_version == "#1 SMP"',
            False,
        ),
        (
            ["--platform-release", "6.8.0"],
            'platform_machine == "x86_64" and platform_release == "6.8.0"',
            True,
        ),
        (
            ["--platform-version", "#1 Ubuntu"],
            'platform_machine == "x86_64" and platform_version == "#1 Ubuntu"',
            True,
        ),
    ],
)
def test_cli_optional_platform_marker_inputs(extra_options, marker, kept):
    options = [
        "--python-version",
        "38",
        "--operating-system",
        "linux",
    ]
    options.extend(extra_options)
    check_marker_requirements(
        requirements_name=zipp_requirements_name(marker),
        expected_name=zipp_expected_name(marker, options),
        extra_options=options,
    )


@pytest.mark.online
@pytest.mark.parametrize(
    "operating_system, extra_options, marker, kept",
    [
        ("linux", [], 'platform_machine == "x86_64"', True),
        ("macos", [], 'platform_machine == "x86_64"', True),
        ("windows", [], 'platform_machine == "x86_64"', True),
        (
            "macos",
            ["--platform-machine", "arm64"],
            'sys_platform == "darwin" and platform_machine == "arm64"',
            True,
        ),
        (
            "macos",
            ["--platform-machine", "arm64"],
            'sys_platform == "darwin" and platform_machine == "x86_64"',
            False,
        ),
        (
            "windows",
            ["--platform-machine", "AMD64"],
            'sys_platform == "win32" and platform_machine == "AMD64"',
            True,
        ),
        (
            "windows",
            [],
            'sys_platform == "win32" and platform_machine == "x86_64"',
            True,
        ),
        (
            "linux",
            ["--platform-machine", "aarch64", "--platform-release", "6.8.0"],
            'sys_platform == "linux" and platform_machine == "aarch64" '
            'and platform_release == "6.8.0"',
            True,
        ),
        (
            "macos",
            [],
            'python_full_version < "3.11" and sys_platform == "darwin"',
            True,
        ),
    ],
)
def test_cli_operating_system_with_optional_platform_markers(
    operating_system, extra_options, marker, kept
):
    options = [
        "--python-version",
        "310",
        "--operating-system",
        operating_system,
    ]
    options.extend(extra_options)
    check_marker_requirements(
        requirements_name=zipp_requirements_name(marker),
        expected_name=zipp_expected_name(marker, options),
        extra_options=options,
    )


@pytest.mark.online
@pytest.mark.parametrize(
    "python_version, operating_system, extra_options, kept",
    [
        ("310", "linux", [], True),
        ("3.10", "linux", [], True),
        ("311", "linux", [], False),
        ("310", "macos", [], False),
        ("310", "windows", [], False),
        ("310", "linux", ["--platform-machine", "aarch64"], False),
        (
            "310",
            "linux",
            ["--platform-machine", "x86_64"],
            True,
        ),
        (
            "39",
            "linux",
            [
                "--platform-machine",
                "x86_64",
                "--platform-release",
                "5.4.0",
                "--platform-version",
                "#1 SMP",
            ],
            True,
        ),
    ],
)
def test_cli_combined_marker_requirements_file(
    python_version, operating_system, extra_options, kept
):
    options = [
        "--python-version",
        python_version,
        "--operating-system",
        operating_system,
    ]
    options.extend(extra_options)
    expected_name = (
        "pep508-combined-marker-requirements-"
        + fixture_stem(python_version, operating_system, *extra_options)
        + "-expected.json"
    )
    check_marker_requirements(
        requirements_name="pep508-combined-marker-requirements.txt",
        expected_name=expected_name,
        extra_options=options,
    )


@pytest.mark.online
def test_cli_python_full_version_marker_requirements_file_without_optional_platform_flags():
    extra_options = [
        "--python-version",
        "310",
        "--operating-system",
        "linux",
    ]
    check_marker_requirements(
        requirements_name="python-full-version-marker-requirements.txt",
        expected_name="python-full-version-marker-requirements.txt-expected.json",
        extra_options=extra_options,
    )


@pytest.mark.online
@pytest.mark.parametrize(
    "operating_system, kept_marker",
    [
        ("linux", 'sys_platform == "linux"'),
        ("macos", 'sys_platform == "darwin"'),
        ("windows", 'sys_platform == "win32"'),
    ],
)
def test_cli_sys_platform_marker_requirements_file(operating_system, kept_marker):
    extra_options = [
        "--python-version",
        "38",
        "--operating-system",
        operating_system,
    ]
    check_marker_requirements(
        requirements_name="sys-platform-marker-requirements.txt",
        expected_name=f"sys-platform-marker-requirements-{operating_system}-expected.json",
        extra_options=extra_options,
    )
