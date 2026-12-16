#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright (c) nexB Inc. and others. All rights reserved.
# ScanCode is a trademark of nexB Inc.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://github.com/aboutcode-org/python-inspector for support or download.
# See https://aboutcode.org for more information about nexB OSS projects.
#

from python_inspector.package_data import get_pypi_bugtracker_url
from python_inspector.package_data import get_pypi_codeview_url
from python_inspector.package_data import get_pypi_homepage_url
from python_inspector.package_data import get_pypi_vcs_url


def test_project_urls_with_repository_and_issues_labels():
    black = {
        "Changelog": "https://github.com/psf/black/blob/main/CHANGES.md",
        "Issues": "https://github.com/psf/black/issues",
        "Repository": "https://github.com/psf/black",
    }
    assert get_pypi_bugtracker_url(black) == "https://github.com/psf/black/issues"
    assert get_pypi_vcs_url(black) == "https://github.com/psf/black"
    assert get_pypi_codeview_url(black) is None
    assert get_pypi_homepage_url(black) is None


def test_project_urls_labels_ignore_case():
    numpy = {
        "homepage": "https://numpy.org",
        "source": "https://github.com/numpy/numpy",
        "tracker": "https://github.com/numpy/numpy/issues",
    }
    assert get_pypi_homepage_url(numpy) == "https://numpy.org"
    assert get_pypi_codeview_url(numpy) == "https://github.com/numpy/numpy"
    assert get_pypi_bugtracker_url(numpy) == "https://github.com/numpy/numpy/issues"
