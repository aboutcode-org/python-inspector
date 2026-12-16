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

import os
from urllib.parse import urlparse, urlunparse

from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional

from packageurl import PackageURL

from _packagedcode.models import PackageData
from _packagedcode.pypi import get_declared_license
from _packagedcode.pypi import get_description
from _packagedcode.pypi import get_keywords
from _packagedcode.pypi import get_parties
from python_inspector import utils_pypi
from python_inspector.resolution import get_python_version_from_env_tag
from python_inspector.utils_pypi import Environment
from python_inspector.utils_pypi import PypiSimpleRepository


async def get_pypi_data_from_purl(
    purl: str,
    environment: Environment,
    repos: List[PypiSimpleRepository],
    prefer_source: bool,
    index_urls: List[str],
) -> Optional[PackageData]:
    """
    Generate `Package` object from the `purl` string of pypi type

    ``purl`` is a package-url of pypi type
    ``environment`` is a `Environment` object defaulting Python version 3.8 and linux OS
    ``repos`` is a list of `PypiSimpleRepository` objects
    ``prefer_source`` is a boolean value to prefer source distribution over wheel,
    if no source distribution is available then wheel is used
    """
    parsed_purl = PackageURL.from_string(purl)
    name = parsed_purl.name
    version = parsed_purl.version
    if not version:
        raise Exception("Version is not specified in the purl")

    # Todo: address the case where several index URLs are passed
    if index_urls:
        # Backward compatibility: If pypi.org is passed as index url, always resolve against it.
        # When multiple index URLs are supported and the todo above is fixed, then this hack can be removed.
        if "https://pypi.org/simple" in index_urls:
            index_url = None
        else:
            index_url = index_urls[0]
    else:
        index_url = None

    base_path = (
        index_url.removesuffix("/simple") + "/pypi" if index_url else "https://pypi.org/pypi"
    )

    api_url = f"{base_path}/{name}/{version}/json"

    from python_inspector.utils import get_response_async

    response = await get_response_async(api_url)
    if not response:
        return None

    info = response.get("info") or {}
    project_urls = info.get("project_urls") or {}
    homepage_url = info.get("home_page") or get_pypi_homepage_url(project_urls)
    code_view_url = get_pypi_codeview_url(project_urls)
    bug_tracking_url = get_pypi_bugtracker_url(project_urls)
    vcs_url = get_pypi_vcs_url(project_urls)
    python_version = get_python_version_from_env_tag(python_version=environment.python_version)
    valid_distribution_urls = []
    sdist_url = await get_sdist_download_url(
        purl=parsed_purl, repos=repos, python_version=python_version
    )

    def canonicalize_url(url: str):
        # Parse the URL into its components
        parsed = urlparse(url)

        # Canonicalize the path component to resolve ".."
        # os.path.normpath will handle segments like '.' and '..'
        canonical_path = os.path.normpath(parsed.path)

        # On Windows, normpath uses backslashes ('\\').
        # We must replace them with forward slashes ('/') for a valid URL path.
        if os.path.sep == "\\":
            canonical_path = canonical_path.replace("\\", "/")

        # Rebuild the URL with the canonicalized path
        # We replace the original path with the new one
        parsed = parsed._replace(path=canonical_path)
        canonical_url = urlunparse(parsed)

        return canonical_url

    if sdist_url:
        valid_distribution_urls.append(sdist_url)

    valid_distribution_urls = [url for url in valid_distribution_urls if url]
    valid_distribution_urls = list(map(canonicalize_url, valid_distribution_urls))

    # if prefer_source is True then only source distribution is used
    # in case of no source distribution available then wheel is used
    if not valid_distribution_urls or not prefer_source:
        wheel_urls = [
            item
            for item in await get_wheel_download_urls(
                purl=parsed_purl,
                repos=repos,
                environment=environment,
                python_version=python_version,
            )
        ]
        wheel_url = choose_single_wheel(wheel_urls)
        if wheel_url:
            valid_distribution_urls.insert(0, canonicalize_url(wheel_url))

    urls = {url.get("url"): url for url in response.get("urls") or []}

    # Sanitize all URLs that are relative and canonicalize them
    urls_sanitized = {}
    for url in urls:
        value = urls.get(url)

        # remove the URL anchor fragment
        url_parsed = urlparse(url)
        url = urlunparse(url_parsed._replace(fragment=""))

        if url.startswith("https"):
            url_sanitized = canonicalize_url(url)
        else:
            url_sanitized = canonicalize_url(base_path + url)

        urls_sanitized[url_sanitized] = value

    def remove_credentials_from_url(url: str):
        # Parse the URL into its components
        parsed = urlparse(url)

        new_netloc = parsed.hostname
        if parsed.port:
            new_netloc += f":{parsed.port}"

        # Create a new parsed result object, replacing the old netloc
        # with our new one that has no credentials.
        parsed = parsed._replace(netloc=new_netloc)
        url_without_credentials = urlunparse(parsed)

        return url_without_credentials

    # iterate over the valid distribution urls and return the first
    # one that is matching.
    for dist_url in valid_distribution_urls:
        if dist_url not in urls_sanitized:
            continue

        url_data = urls_sanitized.get(dist_url)
        digests = url_data.get("digests") or {}

        return PackageData(
            primary_language="Python",
            description=get_description(info),
            homepage_url=homepage_url,
            api_data_url=remove_credentials_from_url(api_url),
            bug_tracking_url=bug_tracking_url,
            code_view_url=code_view_url,
            vcs_url=vcs_url,
            license_expression=info.get("license_expression"),
            declared_license=get_declared_license(info),
            download_url=remove_credentials_from_url(dist_url),
            size=url_data.get("size"),
            md5=digests.get("md5") or url_data.get("md5_digest"),
            sha256=digests.get("sha256"),
            release_date=url_data.get("upload_time"),
            keywords=get_keywords(info),
            parties=get_parties(
                info,
                author_key="author",
                author_email_key="author_email",
                maintainer_key="maintainer",
                maintainer_email_key="maintainer_email",
            ),
            **parsed_purl.to_dict(),
        )

    return None


def choose_single_wheel(wheel_urls: List[str]) -> Optional[str]:
    # fix Issue 240 - TypeError: '<' not supported between instances of 'str' and 'NoneType'
    wheel_urls = [url for url in wheel_urls if url is not None]
    """
    Sort wheel urls descendingly and return the first one
    """
    wheel_urls.sort(reverse=True)
    if wheel_urls:
        return wheel_urls[0]
    else:
        return None


def get_project_url(project_urls: Dict, labels: Iterable[str]) -> Optional[str]:
    """
    Return the first URL of ``project_urls`` found for one of the lowercase
    ``labels``, in ``labels`` order. Labels are free text on PyPI: ignore case.

    For example:
    >>> get_project_url({"Issue tracker": "https://foo.org"}, ["issues", "issue tracker"])
    'https://foo.org'
    """
    urls_by_label = {label.strip().lower(): url for label, url in project_urls.items()}
    for label in labels:
        url = urls_by_label.get(label)
        if url:
            return url
    return None


# These are the labels that _packagedcode.pypi uses for local manifests.


def get_pypi_homepage_url(project_urls: Dict) -> Optional[str]:
    return get_project_url(project_urls, ("homepage", "home", "website"))


def get_pypi_bugtracker_url(project_urls: Dict) -> Optional[str]:
    return get_project_url(
        project_urls,
        ("tracker", "issue tracker", "bug tracker", "issues", "bug reports", "github: issues"),
    )


def get_pypi_codeview_url(project_urls: Dict) -> Optional[str]:
    return get_project_url(project_urls, ("source", "code", "source code"))


def get_pypi_vcs_url(project_urls: Dict) -> Optional[str]:
    return get_project_url(project_urls, ("repository", "github", "gitlab", "github: repo"))


async def get_wheel_download_urls(
    purl: PackageURL,
    repos: List[PypiSimpleRepository],
    environment: Environment,
    python_version: str,
) -> List[str]:
    """
    Return a list of download urls for the given purl.
    """
    download_urls = []
    for repo in repos:
        for wheel in await utils_pypi.get_supported_and_valid_wheels(
            repo=repo,
            name=purl.name,
            version=purl.version,
            environment=environment,
            python_version=python_version,
        ):
            download_urls.append(await wheel.download_url(repo))
    return download_urls


async def get_sdist_download_url(
    purl: PackageURL, repos: List[PypiSimpleRepository], python_version: str
) -> str:
    """
    Return a list of download urls for the given purl.
    """
    for repo in repos:
        sdist = await utils_pypi.get_valid_sdist(
            repo=repo,
            name=purl.name,
            version=purl.version,
            python_version=python_version,
        )
        if sdist:
            return await sdist.download_url(repo)
