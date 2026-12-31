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

from _packagedcode.pypi import PyprojectTomlHandler
from _packagedcode.pypi import poetry_constraint_to_pep440
from python_inspector.api import resolver_api

test_env = FileDrivenTesting()
test_env.test_data_dir = os.path.join(os.path.dirname(__file__), "data", "pyproject")


def parse_pyproject(path):
    packages = list(PyprojectTomlHandler.parse(location=path))
    assert len(packages) == 1
    return packages[0]


def test_parse_pep621_pyproject_toml():
    package = parse_pyproject(test_env.get_test_loc("pep621-pyproject.toml"))
    assert package.datasource_id == "pypi_pyproject_toml"
    assert package.name == "example-project"
    assert package.version == "0.1.0"
    assert package.description == "A PEP 621 test project"
    assert package.extra_data["python_requires"] == ">=3.8"
    assert package.homepage_url == "https://example.org/app"
    assert package.declared_license == {"license": "MIT"}
    assert package.parties[0].name == "Example Author"
    deps = {(dep.extracted_requirement, dep.scope) for dep in package.dependencies}
    assert ("zipp==3.8.0", "install") in deps
    assert ("sphinx>=7", "docs") in deps


def test_parse_poetry_pyproject_toml():
    package = parse_pyproject(test_env.get_test_loc("poetry-pyproject.toml"))
    assert package.name == "poetry-demo"
    assert package.version == "0.2.0"
    assert package.extra_data["python_requires"] == ">=3.8,<4.0.0"
    deps = {(dep.extracted_requirement, dep.scope) for dep in package.dependencies}
    assert ("zipp==3.8.0", "install") in deps
    assert ('colorama; sys_platform == "win32"', "install") in deps
    assert ("pytest<8.0.0,>=7.0.0", "dev") in deps


def test_parse_dynamic_setuptools_dependencies():
    package = parse_pyproject(test_env.get_test_loc("dynamic/pyproject.toml"))
    assert package.name == "dynamic-project"
    deps = [dep.extracted_requirement for dep in package.dependencies]
    assert deps == ["zipp==3.8.0"]


def test_poetry_constraint_to_pep440():
    assert poetry_constraint_to_pep440("^1.2.3") == ">=1.2.3,<2.0.0"
    assert poetry_constraint_to_pep440("^0.2.3") == ">=0.2.3,<0.3.0"
    assert poetry_constraint_to_pep440("^0.0.3") == ">=0.0.3,<0.0.4"
    assert poetry_constraint_to_pep440("~1.2.3") == ">=1.2.3,<1.3.0"
    assert poetry_constraint_to_pep440("*") == ""
    assert poetry_constraint_to_pep440("3.8.0") == "==3.8.0"


def test_api_with_incompatible_pyproject_requires_python():
    location = test_env.get_test_loc("requires-python-pyproject.toml")
    with pytest.raises(Exception, match="python_requires"):
        resolver_api(
            pyproject_files=[location],
            python_version="38",
            operating_system="linux",
        )
