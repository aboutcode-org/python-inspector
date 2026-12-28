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

import packvers
import pytest
from commoncode.system import on_linux
from commoncode.testcase import FileDrivenTesting
from packvers.requirements import Requirement
from test_cli import check_data_results

from _packagedcode import models
from python_inspector.api import get_requirements_from_direct_dependencies
from python_inspector.api import get_resolved_dependencies
from python_inspector.dependencies import get_dependencies_from_requirements
from python_inspector.error import NoVersionsFound
from python_inspector.resolution import PythonInputProvider
from python_inspector.resolution import get_environment_marker_from_environment
from python_inspector.resolution import get_requirements_from_dependencies
from python_inspector.resolution import get_requirements_from_python_manifest
from python_inspector.resolution import is_valid_version
from python_inspector.resolution import parse_reqs_from_setup_py_insecurely
from python_inspector.utils import Candidate
from python_inspector.utils_pypi import Environment
from python_inspector.utils_pypi import PypiSimpleRepository
from python_inspector.utils_pypi import get_current_indexes

# Used for tests to regenerate fixtures with regen=True
REGEN_TEST_FIXTURES = os.getenv("PYINSP_REGEN_TEST_FIXTURES", False)

setup_test_env = FileDrivenTesting()
setup_test_env.test_data_dir = os.path.join(os.path.dirname(__file__), "data")


def check_get_resolved_dependencies(
    requirement: Requirement,
    expected_file,
    python_version,
    operating_system,
    repos=None,
    as_tree=False,
    regen=REGEN_TEST_FIXTURES,
):
    env = Environment(python_version=python_version, operating_system=operating_system)

    results = list(
        get_resolved_dependencies(
            requirements=[requirement],
            environment=env,
            repos=repos or get_current_indexes(),
            as_tree=as_tree,
        )
    )
    check_data_results(results=results, expected_file=expected_file, regen=regen)


@pytest.mark.online
def test_get_resolved_dependencies_with_flask_and_python_310():
    req = Requirement("flask==2.1.2")
    req.is_requirement_resolved = True

    expected_file = setup_test_env.get_test_loc(
        "resolved_deps/flask-310-expected.json", must_exist=False
    )

    check_get_resolved_dependencies(
        req,
        expected_file=expected_file,
        python_version="310",
        operating_system="linux",
        as_tree=False,
    )


@pytest.mark.online
def test_get_resolved_dependencies_with_flask_and_python_310_windows():
    req = Requirement("flask==2.1.2")
    req.is_requirement_resolved = True

    expected_file = setup_test_env.get_test_loc(
        "resolved_deps/flask-310-win-expected.json", must_exist=False
    )

    check_get_resolved_dependencies(
        req,
        expected_file=expected_file,
        python_version="310",
        operating_system="windows",
        as_tree=False,
    )


@pytest.mark.online
def test_get_resolved_dependencies_with_flask_and_python_36():
    req = Requirement("flask")
    req.is_requirement_resolved = False

    expected_file = setup_test_env.get_test_loc(
        "resolved_deps/flask-36-expected.json", must_exist=False
    )

    check_get_resolved_dependencies(
        req,
        expected_file=expected_file,
        python_version="36",
        operating_system="linux",
        as_tree=False,
    )


@pytest.mark.online
def test_get_resolved_dependencies_with_tilde_requirement_using_json_api():
    req = Requirement("flask~=2.1.2")
    req.is_requirement_resolved = False

    expected_file = setup_test_env.get_test_loc(
        "resolved_deps/flask-39-expected.json", must_exist=False
    )

    check_get_resolved_dependencies(
        req,
        expected_file=expected_file,
        python_version="39",
        operating_system="linux",
        as_tree=False,
    )


# fbgemm_gpu-1.2.0+cu118-cp312-cp312-manylinux_2_28_x86_64.whl


@pytest.mark.online
@pytest.mark.skipif(not on_linux, reason="torch is only available for linux.")
def test_get_resolved_dependencies_for_version_containing_local_version_identifier():
    req = Requirement("torchcodec==0.3.0+cu126")
    req.is_requirement_resolved = True

    repos = [PypiSimpleRepository(index_url="https://download.pytorch.org/whl")]
    expected_file = setup_test_env.get_test_loc(
        "resolved_deps/torch-312-expected.json", must_exist=False
    )

    check_get_resolved_dependencies(
        req,
        expected_file=expected_file,
        python_version="312",
        operating_system="linux",
        repos=repos,
        as_tree=False,
    )


@pytest.mark.online
def test_without_supported_wheels():
    req = Requirement("autobahn==22.3.2")
    req.is_requirement_resolved = True
    expected_file = setup_test_env.get_test_loc(
        "resolved_deps/autobahn-310-expected.json", must_exist=False
    )

    check_get_resolved_dependencies(
        req,
        expected_file=expected_file,
        python_version="39",
        operating_system="linux",
        as_tree=False,
    )


def test_is_valid_version():
    parsed_version = packvers.version.parse("2.1.2")
    requirements = {"flask": [Requirement("flask>2.0.0")]}
    bad_versions = []
    identifier = "flask"
    assert is_valid_version(parsed_version, requirements, identifier, bad_versions)


def test_is_valid_version_with_no_specifier():
    parsed_version = packvers.version.parse("2.1.2")
    requirements = {"flask": [Requirement("flask")]}
    bad_versions = []
    identifier = "flask"
    assert is_valid_version(parsed_version, requirements, identifier, bad_versions)


def test_is_valid_version_with_no_specifier_and_pre_release():
    parsed_version = packvers.version.parse("1.0.0b4")
    requirements = {"flask": [Requirement("flask")]}
    bad_versions = []
    identifier = "flask"
    assert is_valid_version(parsed_version, requirements, identifier, bad_versions)


def test_is_valid_version_with_empty_and_non_empty_specifier_and_pre_release():
    parsed_version = packvers.version.parse("1.0.0.dev1+01234abcd")
    requirements = {"flask": [Requirement("flask"), Requirement("flask==1.0.0.dev1+01234abcd")]}
    bad_versions = []
    identifier = "flask"
    assert is_valid_version(parsed_version, requirements, identifier, bad_versions)


def test_get_requirements_from_dependencies():
    dependencies = [
        models.DependentPackage(
            purl="pkg:pypi/django",
            scope="install",
            is_runtime=True,
            is_optional=False,
            is_resolved=False,
            extracted_requirement="django>=1.11.11",
            extra_data=dict(
                is_editable=False,
                link=None,
                hash_options=[],
                is_constraint=False,
                is_archive=False,
                is_wheel=False,
                is_url=False,
                is_vcs_url=False,
                is_name_at_url=False,
                is_local_path=False,
            ),
        )
    ]

    requirements = [str(r) for r in get_requirements_from_dependencies(dependencies)]

    assert requirements == ["django>=1.11.11"]


def test_get_requirements_from_dependencies_with_empty_list():
    assert list(get_requirements_from_dependencies(dependencies=[])) == []


def test_get_requirements_from_dependencies_with_editable_requirements():
    dependencies = [
        models.DependentPackage(
            purl="pkg:pypi/django",
            scope="install",
            is_runtime=True,
            is_optional=False,
            is_resolved=False,
            extracted_requirement="django>=1.11.11",
            extra_data=dict(
                is_editable=True,
                link=None,
                hash_options=[],
                is_constraint=False,
                is_archive=False,
                is_wheel=False,
                is_url=False,
                is_vcs_url=False,
                is_name_at_url=False,
                is_local_path=False,
            ),
        )
    ]

    requirements = [str(r) for r in get_requirements_from_dependencies(dependencies)]

    assert requirements == []


def test_get_requirements_from_python_manifest_securely():
    sdist_location = "tests/data/secure-setup"
    setup_py_emptyrequires = "setup-emptyrequires.py"
    setup_py_norequires = "setup-norequires.py"
    setup_py_requires = "setup-requires.py"
    analyze_setup_py_insecurely = False
    try:
        ret = list(
            get_requirements_from_python_manifest(
                sdist_location,
                sdist_location + "/" + setup_py_norequires,
                [sdist_location + "/" + setup_py_norequires],
                analyze_setup_py_insecurely,
            )
        )
        assert ret == []
    except Exception:
        pytest.fail("Failure parsing setup.py where requirements are not provided.")
    try:
        ret = list(
            get_requirements_from_python_manifest(
                sdist_location,
                sdist_location + "/" + setup_py_emptyrequires,
                [sdist_location + "/" + setup_py_emptyrequires],
                analyze_setup_py_insecurely,
            )
        )
        assert ret == []
    except Exception:
        pytest.fail("Failure getting empty requirements securely from setup.py.")
    with pytest.raises(Exception):
        ret = list(
            get_requirements_from_python_manifest(
                sdist_location,
                sdist_location + "/" + setup_py_requires,
                [sdist_location + "/" + setup_py_requires],
                analyze_setup_py_insecurely,
            ).next()
        )


def test_setup_py_parsing_insecure():
    setup_py_file = setup_test_env.get_test_loc("insecure-setup/setup.py")
    reqs = [str(req) for req in list(parse_reqs_from_setup_py_insecurely(setup_py=setup_py_file))]
    assert reqs == ["isodate", "pyparsing", "six"]


def test_setup_py_parsing_insecure_testpkh():
    setup_py_file = setup_test_env.get_test_loc("insecure-setup-2/setup.py")
    reqs = [str(req) for req in list(parse_reqs_from_setup_py_insecurely(setup_py=setup_py_file))]
    assert reqs == [
        "CairoSVG<2.0.0,>=1.0.20",
        "click>=5.0.0",
        "invenio[auth,base,metadata]>=3.0.0",
        "invenio-records==1.0.*,>=1.0.0",
        "mock>=1.3.0",
    ]


@patch("python_inspector.resolution.PythonInputProvider.get_versions_for_package")
def test_iter_matches(mock_versions):
    repos = get_current_indexes()
    mock_versions.return_value = []
    provider = PythonInputProvider(repos=repos)
    with pytest.raises(NoVersionsFound):
        list(provider._iter_matches("foo-bar", {"foo-bar": []}, {"foo-bar": []}))


def test_pinned_prerelease_satisfies_range_requirement():
    provider = PythonInputProvider()
    candidate = Candidate(
        name="genai-endpoints",
        version=packvers.version.parse("0.2.2rc20251105201257"),
        extras=set(),
    )
    pin = Requirement("genai-endpoints==0.2.2rc20251105201257")
    range_requirement = Requirement("genai-endpoints<0.3.0,>=0.2.1")

    assert provider.is_satisfied_by(pin, candidate)
    assert provider.is_satisfied_by(range_requirement, candidate)


def test_get_candidates_prefers_stable_versions_by_default():
    provider = PythonInputProvider()
    candidates = list(
        provider.get_candidates(
            all_versions=["1.0.0", "1.1.0rc1"],
            requirements={"demo": [Requirement("demo>=1.0.0")]},
            identifier="demo",
            bad_versions=[],
            name="demo",
            extras=set(),
        )
    )

    assert [str(candidate.version) for candidate in candidates] == ["1.0.0"]


def test_get_candidates_keeps_prereleases_when_allowed():
    provider = PythonInputProvider(allow_prereleases=True)
    candidates = list(
        provider.get_candidates(
            all_versions=["1.0.0", "1.1.0rc1"],
            requirements={"demo": [Requirement("demo>=1.0.0")]},
            identifier="demo",
            bad_versions=[],
            name="demo",
            extras=set(),
        )
    )

    assert [str(candidate.version) for candidate in candidates] == ["1.0.0", "1.1.0rc1"]


def test_get_candidates_keeps_pinned_prerelease_without_allow_flag():
    provider = PythonInputProvider()
    candidates = list(
        provider.get_candidates(
            all_versions=["0.2.1", "0.2.2rc20251105201257"],
            requirements={
                "genai-endpoints": [
                    Requirement("genai-endpoints==0.2.2rc20251105201257"),
                    Requirement("genai-endpoints<0.3.0,>=0.2.1"),
                ]
            },
            identifier="genai-endpoints",
            bad_versions=[],
            name="genai-endpoints",
            extras=set(),
        )
    )

    assert [str(candidate.version) for candidate in candidates] == ["0.2.2rc20251105201257"]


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


def test_environment_marker_uses_requested_python_full_version():
    environment = Environment.from_pyver_and_os(python_version="310", operating_system="linux")
    marker_environment = get_environment_marker_from_environment(environment)

    assert marker_environment["python_version"] == "3.10"
    assert marker_environment["python_full_version"] == "3.10.0"
    assert marker_environment["implementation_version"] == "3.10.0"
    assert marker_environment["os_name"] == "posix"
    assert marker_environment["sys_platform"] == "linux"
    assert marker_environment["platform_system"] == "Linux"
    assert marker_environment["implementation_name"] == "cpython"
    assert marker_environment["platform_python_implementation"] == "CPython"
    assert marker_environment["platform_machine"] == "x86_64"
    assert marker_environment["platform_release"] == "5.4.0"
    assert marker_environment["platform_version"] == "#1 SMP"
    assert marker_environment["extra"] == ""
    assert not Requirement('pytest==7.0.0 ; extra == "dev"').marker.evaluate(marker_environment)


def test_environment_marker_uses_optional_platform_inputs():
    environment = Environment.from_pyver_and_os(
        python_version="310",
        operating_system="linux",
        platform_machine="aarch64",
        platform_release="6.8.0",
        platform_version="#1 Ubuntu",
    )
    marker_environment = get_environment_marker_from_environment(environment)

    assert marker_environment["platform_machine"] == "aarch64"
    assert marker_environment["platform_release"] == "6.8.0"
    assert marker_environment["platform_version"] == "#1 Ubuntu"
    assert Requirement('zipp==3.8.0 ; platform_machine == "aarch64"').marker.evaluate(
        marker_environment
    )
    assert not Requirement('zipp==3.8.0 ; platform_machine == "x86_64"').marker.evaluate(
        marker_environment
    )


def test_environment_marker_maps_macos_and_windows_to_pep508_values():
    macos_environment = Environment.from_pyver_and_os(
        python_version="310", operating_system="macos"
    )
    macos_markers = get_environment_marker_from_environment(macos_environment)
    assert macos_markers["sys_platform"] == "darwin"
    assert macos_markers["platform_system"] == "Darwin"
    assert macos_markers["os_name"] == "posix"

    windows_environment = Environment.from_pyver_and_os(
        python_version="310", operating_system="windows"
    )
    windows_markers = get_environment_marker_from_environment(windows_environment)
    assert windows_markers["sys_platform"] == "win32"
    assert windows_markers["platform_system"] == "Windows"
    assert windows_markers["os_name"] == "nt"


@patch(
    "packvers.markers.default_environment",
    return_value=HOST_PYTHON_311_MARKER_ENVIRONMENT,
)
def test_pep508_markers_do_not_use_host_environment(mock_default_environment):
    environment = Environment.from_pyver_and_os(python_version="310", operating_system="macos")
    marker_environment = get_environment_marker_from_environment(environment)

    assert Requirement('zipp==3.8.0 ; sys_platform == "darwin"').marker.evaluate(marker_environment)
    assert not Requirement('zipp==3.8.0 ; sys_platform == "linux"').marker.evaluate(
        marker_environment
    )
    assert not Requirement('zipp==3.8.0 ; os_name == "nt"').marker.evaluate(marker_environment)
    assert Requirement('zipp==3.8.0 ; platform_machine == "x86_64"').marker.evaluate(
        marker_environment
    )


@patch(
    "packvers.markers.default_environment",
    return_value=HOST_PYTHON_311_MARKER_ENVIRONMENT,
)
def test_python_full_version_marker_follows_requested_python_not_host(mock_default_environment):
    environment = Environment.from_pyver_and_os(python_version="310", operating_system="linux")
    marker_environment = get_environment_marker_from_environment(environment)
    requirement = Requirement('pydantic==2.11.7 ; python_full_version < "3.11"')

    assert requirement.marker.evaluate(marker_environment) is True

    environment = Environment.from_pyver_and_os(python_version="311", operating_system="linux")
    marker_environment = get_environment_marker_from_environment(environment)

    assert requirement.marker.evaluate(marker_environment) is False


@patch(
    "packvers.markers.default_environment",
    return_value=HOST_PYTHON_311_MARKER_ENVIRONMENT,
)
def test_direct_dependency_with_python_full_version_marker_is_kept_for_target(
    mock_default_environment,
):
    environment = Environment.from_pyver_and_os(python_version="310", operating_system="linux")
    marker_environment = get_environment_marker_from_environment(environment)
    requirements_file = setup_test_env.get_test_loc("python-full-version-marker-requirements.txt")
    dependencies = list(get_dependencies_from_requirements(requirements_file))

    requirements = list(
        get_requirements_from_direct_dependencies(
            direct_dependencies=dependencies,
            environment_marker=marker_environment,
        )
    )

    assert [requirement.name for requirement in requirements] == ["pydantic"]
