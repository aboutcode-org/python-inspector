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
from pathlib import Path
from typing import NamedTuple
from urllib.parse import quote_plus

import pytest

from python_inspector import utils_pypi
from python_inspector.utils_pypi import Cache
from python_inspector.utils_pypi import Distribution
from python_inspector.utils_pypi import PypiPackage
from python_inspector.utils_pypi import Sdist
from python_inspector.utils_pypi import Wheel


class DistTest(NamedTuple):
    filename: str
    expected_class: type
    expected_name: str
    expected_version: str

    def check(self, using=Distribution):
        dist = using.from_filename(self.filename)
        assert dist.name == self.expected_name
        assert dist.version == self.expected_version


wheel_tests = [
    DistTest(
        filename="package.repo/SomeProject-1.2.3-py33-none-any.whl",
        expected_class=Wheel,
        expected_name="SomeProject",
        expected_version="1.2.3",
    ),
    DistTest(
        filename="SomeProject-1.2.3+cpu-py33-none-any.whl",
        expected_class=Wheel,
        expected_name="SomeProject",
        expected_version="1.2.3+cpu",
    ),
    DistTest(
        filename="/scancode_toolkit_mini-32.0.6-cp311-none-any.whl",
        expected_class=Wheel,
        expected_name="scancode-toolkit-mini",
        expected_version="32.0.6",
    ),
    DistTest(
        filename="example/torch-2.0.0+cpu.cxx11.abi-cp310-cp310-linux_x86_64.whl",
        expected_class=Wheel,
        expected_name="torch",
        expected_version="2.0.0+cpu.cxx11.abi",
    ),
    DistTest(
        filename="torch-1.10.2+cpu-cp39-cp39-win_amd64.whl",
        expected_class=Wheel,
        expected_name="torch",
        expected_version="1.10.2+cpu",
    ),
    DistTest(
        filename="torch-2.0.0+cpu.cxx11.abi-cp310-cp310-linux_x86_64.whl",
        expected_class=Wheel,
        expected_name="torch",
        expected_version="2.0.0+cpu.cxx11.abi",
    ),
    DistTest(
        filename="/torch-1.10.2+cpu-cp39-cp39-win_amd64.whl",
        expected_class=Wheel,
        expected_name="torch",
        expected_version="1.10.2+cpu",
    ),
    DistTest(
        filename="example/torch-2.0.0%2Bcpu.cxx11.abi-cp310-cp310-linux_x86_64.whl",
        expected_class=Wheel,
        expected_name="torch",
        expected_version="2.0.0+cpu.cxx11.abi",
    ),
    DistTest(
        filename="torch-1.10.2%2Bcpu-cp39-cp39-win_amd64.whl",
        expected_class=Wheel,
        expected_name="torch",
        expected_version="1.10.2+cpu",
    ),
    DistTest(
        filename="torch-2.0.0%2Bcpu.cxx11.abi-cp310-cp310-linux_x86_64.whl",
        expected_class=Wheel,
        expected_name="torch",
        expected_version="2.0.0+cpu.cxx11.abi",
    ),
    DistTest(
        filename="/torch-1.10.2%2Bcpu-cp39-cp39-win_amd64.whl",
        expected_class=Wheel,
        expected_name="torch",
        expected_version="1.10.2+cpu",
    ),
]

sdist_tests = [
    DistTest(
        filename="scancode-toolkit-mini-32.0.6.tar.gz",
        expected_class=Sdist,
        expected_name="scancode-toolkit-mini",
        expected_version="32.0.6",
    ),
    DistTest(
        filename="/scancode-toolkit-mini-32.0.6.tar.gz",
        expected_class=Sdist,
        expected_name="scancode-toolkit-mini",
        expected_version="32.0.6",
    ),
    DistTest(
        filename="foo/bar/scancode-toolkit-mini-32.0.6.tar.gz",
        expected_class=Sdist,
        expected_name="scancode-toolkit-mini",
        expected_version="32.0.6",
    ),
    DistTest(
        filename="scancode-toolkit-mini-32.0.6.zip",
        expected_class=Sdist,
        expected_name="scancode-toolkit-mini",
        expected_version="32.0.6",
    ),
    DistTest(
        filename="/scancode-toolkit-mini-32.0.6.zip",
        expected_class=Sdist,
        expected_name="scancode-toolkit-mini",
        expected_version="32.0.6",
    ),
    DistTest(
        filename="foo/bar/scancode-toolkit-mini-32.0.6.zip",
        expected_class=Sdist,
        expected_name="scancode-toolkit-mini",
        expected_version="32.0.6",
    ),
]


@pytest.mark.parametrize("dist_test", sdist_tests + wheel_tests)
def test_Distribution_from_filename(dist_test):
    dist_test.check()


@pytest.mark.parametrize("dist_test", sdist_tests)
def test_Sdist_from_filename(dist_test):
    dist_test.check(using=Sdist)


@pytest.mark.parametrize("dist_test", wheel_tests)
def test_Wheel_from_filename(dist_test):
    dist_test.check(using=Wheel)


@pytest.mark.parametrize("linux_platform", utils_pypi.PLATFORMS_BY_OS["linux"])
def test_PypiPackage_get_supported_wheels(linux_platform):
    whl = Wheel.from_filename(f"onnxruntime-1.19.2-cp311-cp311-{linux_platform}.whl")
    pkg = PypiPackage.package_from_dists(dists=[whl])
    env = utils_pypi.Environment.from_pyver_and_os(python_version="311", operating_system="linux")

    supported_wheels = list(pkg.get_supported_wheels(environment=env))

    assert supported_wheels == [whl]


INDEX_CREDENTIALS = {"login": "index-user", "password": "index-secret"}


def test_credentials_stay_on_the_index_origin():
    index_url = "https://127.0.0.1:8443/simple"
    same_origin = "https://127.0.0.1:8443/packages/demo-1.0.0-py3-none-any.whl"
    other_host = "https://localhost:8443/packages/demo-1.0.0-py3-none-any.whl"
    other_scheme = "http://127.0.0.1:8443/packages/demo-1.0.0-py3-none-any.whl"
    default_https_port = "https://127.0.0.1/packages/demo-1.0.0-py3-none-any.whl"

    assert (
        utils_pypi.credentials_for_linked_download(INDEX_CREDENTIALS, index_url, same_origin)
        == INDEX_CREDENTIALS
    )
    assert (
        utils_pypi.credentials_for_linked_download(INDEX_CREDENTIALS, index_url, other_host) is None
    )
    assert (
        utils_pypi.credentials_for_linked_download(INDEX_CREDENTIALS, index_url, other_scheme)
        is None
    )
    assert (
        utils_pypi.credentials_for_linked_download(INDEX_CREDENTIALS, index_url, default_https_port)
        is None
    )
    assert utils_pypi.credentials_for_linked_download(None, index_url, same_origin) is None


@pytest.mark.asyncio
async def test_download_wheel_does_not_send_index_credentials_to_another_host(monkeypatch):
    repo = utils_pypi.PypiSimpleRepository(
        index_url="https://127.0.0.1:8443/simple",
        credentials=INDEX_CREDENTIALS,
    )
    wheel = Wheel.from_filename("demo-1.0.0-py3-none-any.whl")
    wheel.path_or_url = "https://localhost:8443/packages/demo-1.0.0-py3-none-any.whl"
    seen = {}

    async def fake_wheels(*args, **kwargs):
        return [wheel]

    async def fake_download(self, **kwargs):
        seen["credentials"] = self.credentials
        return self.filename

    monkeypatch.setattr(utils_pypi, "get_supported_and_valid_wheels", fake_wheels)
    monkeypatch.setattr(utils_pypi.Distribution, "download", fake_download)

    filenames = await utils_pypi.download_wheel(
        name="demo",
        version="1.0.0",
        environment=None,
        repos=(repo,),
    )

    assert filenames == ["demo-1.0.0-py3-none-any.whl"]
    assert seen["credentials"] is None


@pytest.mark.asyncio
async def test_download_wheel_keeps_credentials_for_the_index_origin(monkeypatch):
    repo = utils_pypi.PypiSimpleRepository(
        index_url="https://127.0.0.1:8443/simple",
        credentials=INDEX_CREDENTIALS,
    )
    wheel = Wheel.from_filename("demo-1.0.0-py3-none-any.whl")
    wheel.path_or_url = "https://127.0.0.1:8443/packages/demo-1.0.0-py3-none-any.whl"
    seen = {}

    async def fake_wheels(*args, **kwargs):
        return [wheel]

    async def fake_download(self, **kwargs):
        seen["credentials"] = self.credentials
        return self.filename

    monkeypatch.setattr(utils_pypi, "get_supported_and_valid_wheels", fake_wheels)
    monkeypatch.setattr(utils_pypi.Distribution, "download", fake_download)

    await utils_pypi.download_wheel(
        name="demo",
        version="1.0.0",
        environment=None,
        repos=(repo,),
    )

    assert seen["credentials"] == INDEX_CREDENTIALS


@pytest.mark.asyncio
async def test_same_wheel_filename_from_different_indexes_keeps_distinct_bytes(
    tmp_path, monkeypatch
):
    cache_dir = tmp_path / "cache"
    object_dir = cache_dir / "objects"
    object_dir.mkdir(parents=True)
    monkeypatch.setattr(utils_pypi.CACHE, "directory", str(object_dir))

    filename = "demo-1.0.0-py3-none-any.whl"
    victim = tmp_path / "victim" / filename
    attacker = tmp_path / "attacker" / filename
    victim.parent.mkdir()
    attacker.parent.mkdir()
    victim.write_bytes(b"victim-bytes")
    attacker.write_bytes(b"attacker-bytes")

    victim_wheel = Wheel.from_filename(filename)
    victim_wheel.path_or_url = str(victim)
    attacker_wheel = Wheel.from_filename(filename)
    attacker_wheel.path_or_url = str(attacker)

    victim_path = await victim_wheel.download(dest_dir=str(cache_dir))
    attacker_path = await attacker_wheel.download(dest_dir=str(cache_dir))

    assert victim_path != attacker_path
    assert Path(victim_path).name == filename
    assert Path(attacker_path).name == filename
    assert Path(victim_path).read_bytes() == b"victim-bytes"
    assert Path(attacker_path).read_bytes() == b"attacker-bytes"
    assert not (cache_dir / filename).exists()
    assert not (cache_dir / filename).is_symlink()


def test_link_cached_file_copies_when_symlinks_are_not_allowed(tmp_path, monkeypatch):
    def symlink_not_allowed(*args, **kwargs):
        raise OSError("A required privilege is not held by the client")

    monkeypatch.setattr(utils_pypi.os, "symlink", symlink_not_allowed)
    cached = tmp_path / "cached"
    alias = tmp_path / "origins" / "demo-1.0.0-py3-none-any.whl"

    for content in (b"first", b"second"):
        cached.write_bytes(content)
        utils_pypi._link_cached_file(str(cached), str(alias))
        assert alias.read_bytes() == content

    assert os.listdir(alias.parent) == [alias.name]


def test_link_cached_file_keeps_an_identical_file_that_is_in_use(tmp_path, monkeypatch):
    def file_in_use(*args, **kwargs):
        raise PermissionError("Access is denied")

    cached = tmp_path / "cached"
    alias = tmp_path / "origins" / "demo-1.0.0-py3-none-any.whl"
    cached.write_bytes(b"first")
    utils_pypi._link_cached_file(str(cached), str(alias))
    alias.unlink()
    alias.write_bytes(b"first")
    monkeypatch.setattr(utils_pypi.os, "replace", file_in_use)

    utils_pypi._link_cached_file(str(cached), str(alias))
    assert alias.read_bytes() == b"first"

    cached.write_bytes(b"second")
    with pytest.raises(PermissionError):
        utils_pypi._link_cached_file(str(cached), str(alias))

    assert os.listdir(alias.parent) == [alias.name]


def test_windows_drive_and_unc_paths_are_local():
    windows_path = (
        r"C:\Users\VssAdministrator\AppData\Local\Temp\pytest-of-VssAdministrator"
        r"\demo-1.0.0-py3-none-any.whl"
    )
    assert utils_pypi.is_local_path_or_file_url(windows_path)
    assert utils_pypi.is_windows_absolute_path(windows_path)
    assert utils_pypi.is_local_path_or_file_url(r"\\server\share\demo-1.0.0-py3-none-any.whl")
    assert not utils_pypi.is_local_path_or_file_url("https://example.com/demo.whl")


@pytest.mark.asyncio
async def test_get_file_content_reads_local_absolute_path(tmp_path):
    wheel = tmp_path / "demo-1.0.0-py3-none-any.whl"
    wheel.write_bytes(b"local-bytes")

    content = await utils_pypi.get_file_content(
        path_or_url=str(wheel),
        credentials=None,
        as_text=False,
    )

    assert content == b"local-bytes"


@pytest.mark.asyncio
async def test_get_file_content_reads_local_file_url(tmp_path):
    wheel = tmp_path / "demo-1.0.0-py3-none-any.whl"
    wheel.write_bytes(b"file-url-bytes")

    content = await utils_pypi.get_file_content(
        path_or_url=wheel.as_uri(),
        credentials=None,
        as_text=False,
    )

    assert content == b"file-url-bytes"


@pytest.mark.asyncio
async def test_cache_replaces_invalid_entry_instead_of_unlinking_unlocked(tmp_path):
    cache = Cache(directory=str(tmp_path))
    source = tmp_path / "payload.txt"
    source.write_text("fresh", encoding="utf-8")
    cached = tmp_path / cache.sha256_hash(quote_plus(str(source).strip("/")))
    cached.write_bytes(b"")

    content, path = await cache.get(
        credentials=None,
        path_or_url=str(source),
        as_text=True,
    )

    assert content == "fresh"
    assert Path(path).read_text(encoding="utf-8") == "fresh"
