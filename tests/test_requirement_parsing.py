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

from python_inspector.dependencies import get_dependencies_from_requirements
from python_inspector.dependencies import get_extra_data_from_requirements

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def test_get_extra_data_from_requirements():
    req_file = os.path.join(BASE_DIR, "data", "requirements-test.txt")
    expected = [
        {
            "extra_index_urls": [
                "https://pypi.python.org/simple/",
                "https://testpypi.python.org/simple/",
                "https://pypi1.python.org/simple/",
            ],
            "index_url": "https://pypi-index1.python.org/simple/",
        }
    ]
    result = list(get_extra_data_from_requirements(req_file))
    assert expected == result


def test_requirements_file_keeps_pep508_marker_in_extracted_requirement():
    req_file = os.path.join(BASE_DIR, "data", "python-full-version-marker-requirements.txt")
    dependencies = list(get_dependencies_from_requirements(req_file))

    assert len(dependencies) == 1
    dependency = dependencies[0]
    assert dependency.purl == "pkg:pypi/pydantic@2.11.7"
    assert dependency.extracted_requirement == 'pydantic==2.11.7; python_full_version < "3.11"'


def test_requirements_file_keeps_sys_platform_marker_in_extracted_requirement():
    req_file = os.path.join(BASE_DIR, "data", "sys-platform-marker-requirements.txt")
    extracted_requirements = [
        dependency.extracted_requirement
        for dependency in get_dependencies_from_requirements(req_file)
    ]

    assert extracted_requirements == [
        'zipp==3.8.0; sys_platform == "linux"',
        'zipp==3.8.0; sys_platform == "darwin"',
        'zipp==3.8.0; sys_platform == "win32"',
    ]
