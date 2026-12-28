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
from unittest.mock import patch

import pytest
from commoncode.testcase import FileDrivenTesting
from test_cli import check_data_results

from python_inspector.api import get_index_urls
from python_inspector.api import resolver_api

test_env = FileDrivenTesting()
test_env.test_data_dir = os.path.join(os.path.dirname(__file__), "data")

REGEN_TEST_FIXTURES = os.getenv("PYINSP_REGEN_TEST_FIXTURES", False)


@pytest.mark.online
def test_api_with_specifier(regen=REGEN_TEST_FIXTURES):
    expected_file = test_env.get_test_loc("test-api-expected.json", must_exist=False)
    results = resolver_api(
        specifiers=["flask==2.1.2"],
        python_version="3.10",
        operating_system="linux",
    )
    check_data_results(
        results=results.to_dict(generic_paths=True), expected_file=expected_file, regen=regen
    )


@pytest.mark.online
def test_api_with_specifier_pdt(regen=REGEN_TEST_FIXTURES):
    expected_file = test_env.get_test_loc("test-api-pdt-expected.json", must_exist=False)
    results = resolver_api(
        specifiers=["flask==2.1.2"],
        python_version="3.10",
        operating_system="linux",
        pdt_output=True,
    )
    check_data_results(
        results=results.to_dict(generic_paths=True), expected_file=expected_file, regen=regen
    )


@pytest.mark.online
def test_api_with_pylock_file(regen=REGEN_TEST_FIXTURES):
    expected_file = test_env.get_test_loc("test-api-with-pylock-file.json", must_exist=False)
    results = resolver_api(
        python_version="38",
        operating_system="linux",
        pylock_files=[test_env.get_test_loc("pylock.toml")],
        use_pypi_json_api=True,
    )
    check_data_results(
        results=results.to_dict(generic_paths=True), expected_file=expected_file, regen=regen
    )


@pytest.mark.online
def test_api_with_requirement_file(regen=REGEN_TEST_FIXTURES):
    expected_file = test_env.get_test_loc("test-api-with-requirement-file.json", must_exist=False)
    results = resolver_api(
        python_version="3.10",
        operating_system="linux",
        requirement_files=[test_env.get_test_loc("frozen-requirements.txt")],
    )
    check_data_results(
        results=results.to_dict(generic_paths=True), expected_file=expected_file, regen=regen
    )


@pytest.mark.online
def test_api_with_prefer_source(regen=REGEN_TEST_FIXTURES):
    expected_file = test_env.get_test_loc("test-api-with-prefer-source.json", must_exist=False)
    results = resolver_api(
        specifiers=["flask==2.1.2"],
        python_version="3.10",
        operating_system="linux",
        prefer_source=True,
    )
    check_data_results(
        results=results.to_dict(generic_paths=True), expected_file=expected_file, regen=regen
    )


@pytest.mark.online
def test_api_with_recursive_requirement_file(regen=REGEN_TEST_FIXTURES):
    requirement_file = test_env.get_test_loc("recursive_requirements/r.txt")
    expected_file = test_env.get_test_loc(
        "test-api-with-recursive-requirement-file.json", must_exist=False
    )
    results = resolver_api(
        python_version="3.8",
        operating_system="linux",
        requirement_files=[requirement_file],
    )
    check_data_results(
        results=results.to_dict(generic_paths=True), expected_file=expected_file, regen=regen
    )


def test_api_with_no_os():
    with pytest.raises(Exception):
        resolver_api(specifiers=["flask==2.1.2"], python_version="3.10")


def test_api_with_no_pyver():
    with pytest.raises(Exception):
        resolver_api(specifiers=["flask==2.1.2"], operating_system="linux")


def test_api_with_unsupported_os():
    with pytest.raises(ValueError):
        resolver_api(specifiers=["flask==2.1.2"], python_version="3.10", operating_system="foo-bar")


def test_api_with_wrong_pyver():
    with pytest.raises(ValueError):
        resolver_api(specifiers=["flask==2.1.2"], python_version="3.15", operating_system="linux")


@pytest.mark.online
def test_api_with_python_311(regen=REGEN_TEST_FIXTURES):
    expected_file = test_env.get_test_loc("test-api-with-python-311.json", must_exist=False)
    results = resolver_api(
        specifiers=["flask==2.1.2"],
        python_version="3.11",
        operating_system="linux",
        prefer_source=True,
    )
    check_data_results(
        results=results.to_dict(generic_paths=True), expected_file=expected_file, regen=regen
    )


@pytest.mark.online
def test_api_with_lief_python_312(regen=REGEN_TEST_FIXTURES):
    expected_file = test_env.get_test_loc("test-api-with-lief-python-312.json", must_exist=False)
    results = resolver_api(
        specifiers=["lief==0.15.1"],
        python_version="3.12",
        operating_system="linux",
        prefer_source=True,
    )
    check_data_results(
        results=results.to_dict(generic_paths=True), expected_file=expected_file, regen=regen
    )


@pytest.mark.online
def test_api_with_partial_setup_py(regen=REGEN_TEST_FIXTURES):
    expected_file = test_env.get_test_loc("test-api-with-partial-setup-py.json", must_exist=False)
    results = resolver_api(
        python_version="3.11",
        operating_system="linux",
        setup_py_file=test_env.get_test_loc("partial-setup.py"),
        prefer_source=True,
        analyze_setup_py_insecurely=True,
    )
    check_data_results(
        results=results.to_dict(generic_paths=True), expected_file=expected_file, regen=regen
    )


def test_get_index_urls():
    # pass as a tuple
    index_urls = get_index_urls(
        index_urls=("https://pypi.org/simple",),
        extra_data={"extra_index_urls": ["https://pypi.org/simple", "https://example.com/simple"]},
    )

    expected = ["https://example.com/simple", "https://pypi.org/simple"]

    assert sorted(list(index_urls)) == expected

    # pass as a string
    index_urls = get_index_urls(
        index_urls=("https://pypi.org/simple"),
        extra_data={"extra_index_urls": ["https://pypi.org/simple", "https://example.com/simple"]},
    )

    assert sorted(list(index_urls)) == expected

    index_urls = get_index_urls(
        index_urls=("https://pypi.org/simple",),
        extra_data={"index_url": "https://pypi.org/simple"},
    )

    assert index_urls == ("https://pypi.org/simple",)

    # --index-url replaces the configured default instead of appending to it
    index_urls = get_index_urls(
        index_urls=("https://pypi.org/simple", "https://download.pytorch.org/whl"),
        extra_data={"index_url": "https://private.example/simple"},
    )
    assert index_urls == ("https://private.example/simple",)

    # --extra-index-url is still combined with the selected --index-url
    index_urls = get_index_urls(
        index_urls=("https://pypi.org/simple",),
        extra_data={
            "index_url": "https://private.example/simple",
            "extra_index_urls": ["https://extra.example/simple"],
        },
    )
    assert index_urls == ("https://private.example/simple", "https://extra.example/simple")


HOST_PYTHON_311_MARKER_ENVIRONMENT = {
    "implementation_name": "cpython",
    "implementation_version": "3.11.0",
    "os_name": "posix",
    "platform_machine": "x86_64",
    "platform_release": "6.8.0",
    "platform_system": "Linux",
    "platform_version": "#1",
    "python_full_version": "3.11.0",
    "platform_python_implementation": "CPython",
    "python_version": "3.11",
    "sys_platform": "linux",
}


def _package_names(results):
    return sorted(package["name"] for package in results.packages)


@pytest.mark.online
@patch(
    "packvers.markers.default_environment",
    return_value=HOST_PYTHON_311_MARKER_ENVIRONMENT,
)
def test_api_resolves_requirements_file_with_python_full_version_marker(
    mock_default_environment,
):
    requirement_file = test_env.get_test_loc("python-full-version-marker-requirements.txt")
    results = resolver_api(
        python_version="310",
        operating_system="linux",
        requirement_files=[requirement_file],
        pdt_output=True,
    )

    parsed_dependency = results.files[0]["package_data"][0]["dependencies"][0]
    assert parsed_dependency["extracted_requirement"] == (
        'pydantic==2.11.7; python_full_version < "3.11"'
    )
    assert "pydantic" in _package_names(results)
    assert [node["key"] for node in results.resolution] == ["pydantic"]


@pytest.mark.online
@patch(
    "packvers.markers.default_environment",
    return_value=HOST_PYTHON_311_MARKER_ENVIRONMENT,
)
def test_api_skips_requirements_file_marker_that_does_not_match_target_python(
    mock_default_environment,
):
    requirement_file = test_env.get_test_loc("python-full-version-marker-requirements.txt")
    results = resolver_api(
        python_version="311",
        operating_system="linux",
        requirement_files=[requirement_file],
        pdt_output=True,
    )

    parsed_dependency = results.files[0]["package_data"][0]["dependencies"][0]
    assert "python_full_version" in parsed_dependency["extracted_requirement"]
    assert results.packages == []
    assert results.resolution == []
