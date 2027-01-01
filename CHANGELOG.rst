Changelog
=========

v0.15.7
-----------
- Resolve dependencies declared in a ``pyproject.toml`` file. Pass
  ``--pyproject`` to read PEP 621 ``[project]`` metadata, including
  ``dependencies``, ``optional-dependencies``, and ``requires-python``.
  Setuptools dynamic dependency files and Poetry
  ``[tool.poetry.dependencies]`` are also accepted. Optional extras and
  Poetry groups are recorded in the parsed file data; resolution uses
  the install requirements, as it does for ``setup.py``.
  https://github.com/aboutcode-org/python-inspector/issues/197
- Resolve explicitly pinned pre-release versions together with ordinary
  range requirements. Candidate selection already accepted a pin such as
  ``genai-endpoints==0.2.2rc20251105201257``, but the later satisfaction
  check rejected that pre-release against ``<0.3.0,>=0.2.1`` and raised
  ``InconsistentCandidate``. Pre-release versions can also be kept eligible
  when a stable version matches by passing ``--pre`` or
  ``--allow-prereleases``.
  https://github.com/aboutcode-org/python-inspector/issues/257
- Avoid Windows ``PermissionError`` (WinError 32) when pytest-xdist workers
  share the download cache. An invalid cache entry was deleted without the
  cache lock, while another worker still had the same file open. Cache
  checks and writes now take the lock, replace files atomically, and retry
  sharing violations.
- Read local wheel and sdist paths on Windows. Cache fetches treated only
  POSIX paths starting with ``/`` as local files, so a Windows drive path
  raised ``Unsupported URL scheme``.
- Evaluate every PEP 508 environment marker against the requested
  ``--python-version`` and ``--operating-system``. Marker evaluation
  previously overrode only ``python_version``, ``platform_system``, and
  ``sys_platform``, so omitted fields such as ``python_full_version``
  came from the interpreter running python-inspector. A requirement such
  as ``pydantic==2.11.7 ; python_full_version < '3.11'`` was dropped when
  the tool ran on Python 3.11 even if ``--python-version 310`` was set.
  ``macos`` now maps to ``sys_platform`` ``darwin`` and ``windows`` maps
  to ``win32``. ``platform_machine``, ``platform_release``, and
  ``platform_version`` default to the Linux fallbacks ``x86_64``,
  ``5.4.0``, and ``#1 SMP``. They can also be set with the optional
  ``--platform-machine``, ``--platform-release``, and
  ``--platform-version`` options. ``extra`` is set to an empty string
  when no extra is selected.
  https://github.com/aboutcode-org/python-inspector/issues/239

- Copy a cached download to its per-origin path when the system does not
  allow symlinks, as on Windows without Developer Mode. Resolving any
  requirement failed there with ``OSError: [WinError 1314]``.
  https://github.com/aboutcode-org/python-inspector/issues/298

v0.15.6
-----------
- Stop a shared download cache from mixing wheels that share a filename.
  Downloads were stored by URL, then a second name ``cache/<filename>`` was
  replaced for every later download of that filename. The resolver opened that
  shared path, so another job using the same cache could retarget it after the
  first download and before parse. The report still used the trusted URL and
  digest, while the dependencies came from the other wheel. Each URL now has
  its own cache path, and the resolver reads that path.

v0.15.5
-----------
- Honor ``--index-url`` in a requirements file by replacing the configured
  default index. The file option was appended after the existing indexes, so
  the default, usually public PyPI, stayed first. Resolution could then select
  a same name and version from that default and omit dependencies that pip
  installs from the index named in the file. ``--index-url`` now replaces the
  current index list, and ``--extra-index-url`` is still appended.

v0.15.4
-----------
- Stop sending private-index credentials to wheel hosts that are not the index.
  Netrc credentials were chosen for the index hostname and stored on the
  repository. Wheel downloads then copied those credentials onto every linked
  wheel, and the HTTP helper sent them as Basic authentication. A private feed
  can link a wheel on another host, such as a public mirror or CDN, so that
  host received the index token on a new request. Credentials are now attached
  only when the wheel URL has the same origin as the index URL: scheme,
  hostname, and port. A wheel served by the index itself still receives them.

v0.15.3
-----------
- Add support for PEP 751 pylock.toml lock files as input.
- Stop sdist extraction from writing outside the cache.
  ``tarfile.extractall()`` was called with no filter. On Python 3.13 the default
  tar policy still extracts a member whose name is an absolute path, so a
  crafted sdist could change a file outside the cache while resolution
  succeeded. The stdlib ``data`` filter keeps that member by stripping the
  leading slash. Extraction now uses one restrictive filter on every supported
  interpreter. A member is rejected when its resolved destination leaves a
  fresh extraction directory, and so are symbolic and hard links that point
  outside that directory. The package directory is checked again before
  ``setup.py``, ``setup.cfg``, or ``requirements.txt`` are read.

v0.15.2
-----------
- Correct the version number in the CLI and setup.cfg.

v0.15.1
-----------

- Fetch package metadata from private artifactory if specified https://github.com/aboutcode-org/python-inspector/pull/261
- Add zip file cache validation https://github.com/aboutcode-org/python-inspector/pull/256


v0.15.0
-----------

- Drop support for python3.9 and add support for python3.14
- Ensure that cached file is not empty before use https://github.com/aboutcode-org/python-inspector/pull/251
- Filter out empty values from install_requires https://github.com/aboutcode-org/python-inspector/pull/250

v0.14.4
-----------

- Cleanup requirement string to avoid packvers parsing issues https://github.com/aboutcode-org/python-inspector/pull/244
- Fix resolution issues for pre-release versions https://github.com/aboutcode-org/python-inspector/pull/248

v0.14.3
-----------

- Update version number displayed in CLI, forgotten from previous releases.


v0.14.2
-----------

- Respect the HTTP_PROXY environment variable.


v0.14.1
-----------

- Improve netrc support with aiohttp. Also fix related bugs.


v0.14.0
-----------

- Speed up downloads with asyncio

- Introduce file-based locking when reading and writing
  python package archives to avoid accessing partial zip and tarballs.

- New settings featuring environment variables and .env file to store settings and defaults.

  - This also changes the CACHE_THIRDPARTY_DIR environment variable: it used to default first
    to ".cache/python_inspector" and if not writable, it would fallback to home
    "~/.cache/python_inspector".  The new behavior is to only use the "~/.cache/python_inspector"
    in the home directory. You can configure this directory to any other value.

  - Another change is that pypi.org is no longer systematically added as an index URL for
    resolution. Instead the list of configured index URLs is used, and only defaults to pypi.org
    if not provided.

  - Another change is that it is possible to only use the provided or configured index URLs
    and skip other URLs from requirements that are not in these configured URLs.

  - Calling utils_pypi.download_sdist or utils_pypi.download_wheel requires a non-empty list
    of PypiSimpleRepository.

  - python_inspector.utils_pypi.Distribution.download_url is now a method, not a property

  - The command line has again a default OS and Python version set.

  - Default option values are reported in the JSON results. They were skipped before.

- Drop support for running on Python 3.8. You can still resolve dependencies for Python 3.8.
  The default command line tool Python version used for resolution is now 3.9.

- Add support for the latest Python and OS versions.

- Merge latest skeleton and adopt ruff for code formatting.

- Fix misc bugs.


v0.13.1
-----------

- Fix ResolutionImpossible for lief==0.15.1 #202
- Add license expression data from pypi API #208
- Add python 3.13 in python-inspector #196
- Update homepage_url and fix CI and tests


v0.12.1
-----------

- Update link references of ownership from nexB to aboutcode-org


v0.12.0
-----------

- Add support for Python3.12


v0.11.0
-----------

- Add ignore error mode.
- Fix missing index_urls parsing.


v0.10.0
-----------

- Fix resolving requirements with percent encoded characters.


v0.9.8
-------------

- Add the ability to handle relative links.


v0.9.7
-------------

- Fix resolution of setup files which partially have dynamic dependencies.


v0.9.6
-------------

- Mock the actual setup provider defined in setup.py.
- Update dependency resolvelib to latest.

v0.9.5
-------------

- Update readme with test instructions.
- Fail gracefully at parsing setup.py with no deps.
- Support comments in netrc file #107.


v0.9.4
------

- Create PyPI cache location in the home directory if a cache directory cannot be made at the
  project root.
- Replace packaging with packvers.
- Prevent duplicated package versions.


v0.9.3
------

- Add support for recursive requirements.
- Add python 3.11 as a valid python version in choices.
- Operating system and python version are now required fields in CLI.
- Add dot versions (3.6, 3.7, 3.8, 3.9, 3.10, 3.11, 2.7) with
  current python version choices for CLI (36, 37, 38, 39, 310, 311, 27).


v0.9.2
------

- Make os and python version as mandatory input parameters.
- Do not return duplicates binaries.
- Return empty list for resolved dependencies graph in case of no dependencies
  are found #94 https://github.com/nexB/python-inspector/issues/94.


v0.9.1
------

- Add --prefer-source option, to prefer source packages over binary ones
  if no source distribution is available then binary distributions are used.


v0.9.0
------

- Add API function for using cleanly as a library.
- Add support for setuptools.setup in live evaluation.
- Do not fail if no direct dependencies are provided.


v0.8.5
------

- Adapt python-inspector output according to SCTK output.


v0.8.4
------

- Raise error for non existing package.


v0.8.3
------

- Bump dependencies version in tests.


v0.8.2
------

- For a package that doesn't have a single stable release use the latest pre-release version.


v0.8.1
------

- Version v0.7.2 was tagged with the same commit as v0.7.1, so this is
  a new release with the correct commit.


v0.8.0
------

- Change Output Format to look like ScanCode-Toolkit #68
  https://github.com/nexB/python-inspector/issues/68 , we have removed
  "requirements" from the ouptut and added a new field "files".


v0.7.1
------

- Correct version reporting #70
  https://github.com/nexB/python-inspector/issues/70 .


v0.7.0
------

- Enable live evaluation of the "setup.py" that use computed arguments.
  When this occurs, a live evaluation of the Python code is the only working
  solution short of a full installation. Because this can be a security issue,
  there is a new "--analyze-setup-py-insecurely" command line option to enable this feature.
  Note that this not more insecure than actually installing a PyPI package.
- Add metadata for packages.


v0.6.5
------

- Add --version option.


v0.6.4
------

- Add support for setup.py


v0.6.3
------

- Ensure to filter out top level dependencies on the basis of their environment markers
- Do not ignore files on basis of name


v0.6.2
------

- Ignore invalid requirement files on basis of name
- Use netrc file from home directory if not present


v0.6.1
------

- Use latest ScanCode toolkit packagedcode including the ability to collect
  extra index URLs from requirements.txt
- Use new pipdeptree-like format for improved compatibility
- Rename command line tool name from "dad" to "python-inspector"


v0.5.0
------

Initial release.
