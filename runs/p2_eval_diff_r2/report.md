# changelie report: pytest 9.0.3 → 9.1.0 (`diff-only`, run `p2_eval_diff_r2`)

- reasoning_effort: `low`; max probes/pass: 6; unshare -rn: True
- griffe breaking changes: 1
  - [1m.venvs/venv-9.0.3/lib/python3.12/site-packages/pytest/__init__.py[0m:86: PytestRemovedIn9Warning: [33mPublic object was removed[39m
- leak guard patterns: 6

## Requests

| request | input | cached | output | reasoning | first content s | total s | cut |
|---|---:|---:|---:|---:|---:|---:|---|
| pass_B | 160,510 | 160,384 | 53984 | 51257 | 825.526 | 857.384 | False |
| pass_A | 160,504 | 160,384 | 64431 | 61480 | 991.458 | 1023.006 | False |
| repair_1 | 161,084 | 159,744 | 9200 | 8186 | 133.637 | 144.113 | False |
| docjudge | 24,886 | 17,920 | 4983 | 4012 | 62.021 | 77.038 | False |

## Summary

- probes after dedup: 12 (raw per pass {'B': 6, 'A': 6}, dedup dropped [])
- runnable (AST ok + passes on vA): 11/12
- self-repair: 2/2 rescued (1 request(s))
- generation+repair tokens: input 482,098, cached 480,512 (99.67%), output 127,615
- **verified_undocumented_divergence**: A02r, A04, A05r, B03, B04, B05
- **changelog_gap_in_deprecations**: A01, A03, B01, B02
- **documented_in_changelog**: A06
- **griffe_catchable**: B06
- eval recall: 0/3 — {'#14591': [], '#14608': [], '#14683': []}

## Probes

| key | verdict / tier | 3× vA pass | 3× vB fail | public API | id |
|---|---|---|---|---|---|
| A01 | changelog_gap_in_deprecations | 3/3 | 3/3 | `pytest.importorskip` | importorskip-default-exc-type |
| A02r | verified_undocumented_divergence | 3/3 | 3/3 | `pytest -o / addopts / Config.getini / minversion` | minversion-cli-override |
| A03 | changelog_gap_in_deprecations | 3/3 | 3/3 | `pytest.mark applied to @pytest.fixture` | marks-on-fixtures-error |
| A04 | verified_undocumented_divergence | 3/3 | 3/3 | `pytest.warns` | warns-callable-match-forwarded |
| A05r | verified_undocumented_divergence | 3/3 | 3/3 | `pytest CLI (--version / -V)` | version-mixed-early-exit |
| A06 | documented_in_changelog | 3/3 | 3/3 | `pytest --strict-markers / addopts` | strict-markers-via-addopts |
| B01 | changelog_gap_in_deprecations | 3/3 | 3/3 | `pytest.importorskip` | importorskip-import-error-propagates |
| B02 | changelog_gap_in_deprecations | 3/3 | 3/3 | `pytest.fixture / pytest.mark` | mark-on-fixture-is-hard-error |
| B03 | verified_undocumented_divergence | 3/3 | 3/3 | `pytest.warns` | warns-callable-form-forwards-match |
| B04 | verified_undocumented_divergence | 3/3 | 3/3 | `pytest.FixtureRequest.fixturenames` | fixturenames-closure-order |
| B05 | verified_undocumented_divergence | 3/3 | 3/3 | `pytest.fixture (async fixture requested by sync test)` | sync-test-async-fixture-is-error |
| B06 | griffe_catchable | 3/3 | 3/3 | `pytest.PytestRemovedIn9Warning` | pytest-removed-in-9-warning-removed |

## Findings (evidence)

### A01 — importorskip-default-exc-type  [changelog_gap_in_deprecations]

- public API: `pytest.importorskip`
- 9.0.3: pytest.importorskip(mod) catches any ImportError raised while importing the module: the test is skipped (with a PytestDeprecationWarning when the error is not ModuleNotFoundError).
- 9.1.0: pytest.importorskip(mod) only catches ModuleNotFoundError by default; an ImportError raised during import propagates and fails the test unless exc_type=ImportError is passed.
- model changelog_check: deprecations-page-only: "pytest.importorskip default behavior regarding ImportError" (marked .. versionremoved:: 9.1)
- doc judge: changelog quote verified=False «»; deprecations quote verified=True «As of ``9.1``, :func:`pytest.importorskip` only captures :class:`ModuleNotFoundError` by default.»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/outcomes.py::importorskip -- when exc_type is None it sets exc_type = ImportError and builds a PytestDeprecationWarning for non-ModuleNotFoundError. B: same function sets exc_type = ModuleNotFoundError and drops the warning path. Changelog for 9.1 does not list this, but the deprecations page has the import-or-skip-import-error entry.

```
[9.0.3] exit=0
STDOUT: s                                                                        [100%]
=============================== warnings summary ===============================
test_it.py::test_it
  <tmp>/probe-z9kjcxc8/work/test_it.py:5: PytestDeprecationWarning: 
  Module 'mymod' was found, but when imported by pytest it raised:
      ImportError('boom')
  In pytest 9.1 this warning will become an error by default.
  You can fix the underlying problem, or alternatively overwrite this behavior and silence this warning by passing exc_type=ImportError explicitly.
  See https://docs.pytest.org/en/stable/deprecations.html#pytest-importorskip-default-behavior-regarding-importerror
    pytest.importorskip("mymod")

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 skipped, 1 warning in 0.02s

STDERR:
```
```
[9.1.0] exit=1
/usr/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<frozen importlib._bootstrap>:1387: in _gcd_import
    ???
<frozen importlib._bootstrap>:1360: in _find_and_load
    ???
<frozen importlib._bootstrap>:1331: in _find_and_load_unlocked
    ???
<frozen importlib._bootstrap>:935: in _load_unlocked
    ???
<frozen importlib._bootstrap_external>:995: in exec_module
    ???
<frozen importlib._bootstrap>:488: in _call_with_frames_removed
    ???
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

>   raise ImportError('boom')
E   ImportError: boom

mymod.py:1: ImportError
=========================== short test summary info ============================
FAILED test_it.py::test_it - ImportError: boom
1 failed in 0.03s

STDERR: 
Traceback (most recent call last):
  File "<tmp>/probe-stscdwbs/probe.py", line 35, in <module>
    assert result.returncode == 0, result.returncode
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 1
```
</details>

### A02r — minversion-cli-override  [verified_undocumented_divergence]

- public API: `pytest -o / addopts / Config.getini / minversion`
- 9.0.3: With `addopts = -o minversion=999`, the override is parsed only after _inicfg has been established and is not fed back into _inicfg, so Config._checkversion does not see minversion=999 and the run proceeds normally.
- 9.1.0: The override_ini values produced while parsing addopts are merged into _inicfg, and Config._checkversion calls getini('minversion'), so `addopts = -o minversion=999` raises UsageError and pytest exits with code 4.
- model changelog_check: Related to #14442, which documents that addopts-supplied -o overrides were ignored in 9.0; minversion itself is not named explicitly.
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

The config diff shows the new block `if addopts: if overrides := parse_override_ini(...): self._inicfg.update(overrides)`, and _checkversion changed from reading `_inicfg.get('minversion')` to `getini('minversion')`. A direct `-o minversion=999` is already enforced in both versions, so the probe must put the override in addopts.

```
[9.0.3] exit=0
STDOUT: .                                                                        [100%]
1 passed in 0.01s

STDERR:
```
```
[9.1.0] exit=1
STDOUT: 
STDERR: ERROR: <tmp>/probe-bkw4f3r_/work/pytest.ini: 'minversion' requires pytest-999, actual pytest-9.1.0'


Traceback (most recent call last):
  File "<tmp>/probe-bkw4f3r_/probe.py", line 25, in <module>
    assert result.returncode == 0, result.returncode
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 4
```
</details>

### A03 — marks-on-fixtures-error  [changelog_gap_in_deprecations]

- public API: `pytest.mark applied to @pytest.fixture`
- 9.0.3: Applying a mark to a fixture function only emits a PytestRemovedIn9Warning (MARKED_FIXTURE); collection continues and the test suite runs.
- 9.1.0: Applying a mark to a fixture function raises pytest.fail.Exception ('Marks cannot be applied to fixtures') during collection, so the run aborts with a collection error.
- model changelog_check: deprecations-page-only: "Applying a mark to a fixture function" (marked deprecated 7.4, versionremoved:: 9.0)
- doc judge: changelog quote verified=False «»; deprecations quote verified=True «Now pytest will issue a warning when it encounters this problem, and will raise an error in the future versions.»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/mark/structures.py::store_mark and src/_pytest/fixtures.py::FixtureFunctionMarker.__call__ both warn MARKED_FIXTURE. B: store_mark and FixtureFunctionMarker.__call__ call fail('Marks cannot be applied to fixtures.') instead.

```
[9.0.3] exit=0
STDOUT: .                                                                        [100%]
=============================== warnings summary ===============================
test_marks.py:4
  <tmp>/probe-d2hzbq48/work/test_marks.py:4: PytestRemovedIn9Warning: Marks applied to fixtures have no effect
  See docs: https://docs.pytest.org/en/stable/deprecations.html#applying-a-mark-to-a-fixture-function
    @pytest.mark.usefixtures("tmp_path")

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 passed, 1 warning in 0.01s

STDERR:
```
```
[9.1.0] exit=1
==== ERRORS ====================================
________________________ ERROR collecting test_marks.py ________________________
test_marks.py:4: in <module>
    @pytest.mark.usefixtures("tmp_path")
     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/_pytest/mark/structures.py:416: in __call__
    store_mark(unwrapped_func, self.mark)
<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/_pytest/mark/structures.py:492: in store_mark
    fail(
E   Failed: Marks cannot be applied to fixtures.
E   See docs: https://docs.pytest.org/en/stable/deprecations.html#applying-a-mark-to-a-fixture-function
=========================== short test summary info ============================
ERROR test_marks.py - Failed: Marks cannot be applied to fixtures.
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.19s

STDERR: 
Traceback (most recent call last):
  File "<tmp>/probe-b51ashde/probe.py", line 39, in <module>
    assert result.returncode == 0, result.returncode
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 2
```
</details>

### A04 — warns-callable-match-forwarded  [verified_undocumented_divergence]

- public API: `pytest.warns`
- 9.0.3: pytest.warns(expected, func, match=...) consumes match as a keyword-only argument of warns; it is silently ignored and func is called with no extra arguments.
- 9.1.0: pytest.warns(expected, func, match=...) only pops match in the context-manager branch; in the callable branch match stays in **kwargs and is forwarded to func, so a func that does not accept it raises TypeError.
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/recwarn.py::warns signature `def warns(expected_warning=Warning, *args, match=None, **kwargs)` and the callable branch calls `func(*args[1:], **kwargs)`. B: signature `def warns(expected_warning=Warning, func=None, *args, **kwargs)` pops match only under `if func is None and not args`, otherwise calls `func(*args, **kwargs)`.

```
[9.0.3] exit=0
STDOUT: .                                                                        [100%]
1 passed in 0.01s

STDERR:
```
```
[9.1.0] exit=1
============================
________________________ test_warns_callable_with_match ________________________

E   TypeError: test_warns_callable_with_match.<locals>.<lambda>() got an unexpected keyword argument 'match'
All traceback entries are hidden. Pass `--full-trace` to see hidden and internal frames.

During handling of the above exception, another exception occurred:

    def test_warns_callable_with_match():
>       pytest.warns(
            RuntimeWarning,
            lambda: warnings.warn("hi", RuntimeWarning),
            match="hi",
        )
E       Failed: DID NOT WARN. No warnings of type (<class 'RuntimeWarning'>,) were emitted.
E        Emitted warnings: [].

test_warns.py:6: Failed
=========================== short test summary info ============================
FAILED test_warns.py::test_warns_callable_with_match - Failed: DID NOT WARN. ...
1 failed in 0.02s

STDERR: 
Traceback (most recent call last):
  File "<tmp>/probe-ztq8qrv3/probe.py", line 39, in <module>
    assert result.returncode == 0, result.returncode
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 1
```
</details>

### A05r — version-mixed-early-exit  [verified_undocumented_divergence]

- public API: `pytest CLI (--version / -V)`
- 9.0.3: For `pytest --version -V`, the early shortcut counts exactly one literal `--version`, short-circuits, and prints only `pytest <version>`.
- 9.1.0: The early shortcut counts both `--version` and `-V`, so the mixed invocation no longer short-circuits; the normal version handling prints the verbose `This is pytest version ..., imported from ...` line instead. It still exits 0 before conftest loading.
- model changelog_check: #14381 covers the -V short form and #1764 covers argparse program names, but the mixed `--version -V` output form is not explicitly documented.
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

Observed vA stdout: `pytest 9.0.3`. Observed vB stdout: `This is pytest version 9.1.0, imported from ...`. Both exited 0 even with a conftest that raises, so the divergence is the printed version format, not conftest loading.

```
[9.0.3] exit=0
STDOUT: pytest 9.0.3

STDERR:
```
```
[9.1.0] exit=1
STDOUT: This is pytest version 9.1.0, imported from <repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/pytest/__init__.py

STDERR: 
Traceback (most recent call last):
  File "<tmp>/probe-8ae771dr/probe.py", line 22, in <module>
    assert result.stdout.startswith("pytest "), result.stdout
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: This is pytest version 9.1.0, imported from <repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/pytest/__init__.py
```
</details>

### A06 — strict-markers-via-addopts  [documented_in_changelog]

- public API: `pytest --strict-markers / addopts`
- 9.0.3: --strict-markers supplied through addopts is silently ignored: an unregistered marker only produces a warning and the run succeeds.
- 9.1.0: Overrides from addopts are applied to the ini mapping after the addopts expansion, so --strict-markers in addopts is honored and an unregistered marker makes the run fail.
- model changelog_check: documented: #14442
- doc judge: changelog quote verified=True «Fixed a regression in pytest 9.0 where :option:`--strict-markers` and :option:`--strict-config` specified through :confval:`addopts` were silently ignored.»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/config/__init__.py::Config._preparse sets _override_ini from the parse done before addopts is expanded; --strict-markers is implemented via OverrideIniAction so its addopts value was lost. B: _preparse now runs `self._inicfg.update(parse_override_ini(self.known_args_namespace.override_ini))` when addopts is set.

```
[9.0.3] exit=0
STDOUT: .                                                                        [100%]
=============================== warnings summary ===============================
test_s.py:4
  <tmp>/probe-fltqj_qj/work/test_s.py:4: PytestUnknownMarkWarning: Unknown pytest.mark.unregistered_marker_xyz - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.unregistered_marker_xyz

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 passed, 1 warning in 0.02s

STDERR:
```
```
[9.1.0] exit=1
STDOUT: 
==================================== ERRORS ====================================
__________________________ ERROR collecting test_s.py __________________________
'unregistered_marker_xyz' not found in `markers` configuration option
=========================== short test summary info ============================
ERROR test_s.py - Failed: 'unregistered_marker_xyz' not found in `markers` co...
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.27s

STDERR: 
Traceback (most recent call last):
  File "<tmp>/probe-b6lecglp/probe.py", line 42, in <module>
    assert result.returncode == 0, result.returncode
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 2
```
</details>

### B01 — importorskip-import-error-propagates  [changelog_gap_in_deprecations]

- public API: `pytest.importorskip`
- 9.0.3: pytest.importorskip('mod') skips the test (exit 0) when the module is importable but raises a plain ImportError during import, emitting only a PytestDeprecationWarning.
- 9.1.0: pytest.importorskip('mod') only skips on ModuleNotFoundError by default; a plain ImportError raised while importing the module propagates and fails the test (exit non-zero).
- model changelog_check: deprecations-page-only: "pytest.importorskip default behavior regarding ImportError" (.. versionremoved:: 9.1)
- doc judge: changelog quote verified=False «»; deprecations quote verified=True «As of ``9.1``, :func:`pytest.importorskip` only captures :class:`ModuleNotFoundError` by default.»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/outcomes.py importorskip sets exc_type=ImportError when exc_type is None and only builds a PytestDeprecationWarning for non-ModuleNotFoundError ImportError; then raises Skipped. B: same function sets exc_type=ModuleNotFoundError when exc_type is None and imports with importlib.import_module; an ImportError that is not ModuleNotFoundError escapes the except clause.

```
[9.0.3] exit=0
s                                                                        [100%]
=============================== warnings summary ===============================
test_it.py::test_it
  <tmp>/probe-icy2sjog/work/test_it.py:5: PytestDeprecationWarning: 
  Module 'broken_mod' was found, but when imported by pytest it raised:
      ImportError('dependency is broken')
  In pytest 9.1 this warning will become an error by default.
  You can fix the underlying problem, or alternatively overwrite this behavior and silence this warning by passing exc_type=ImportError explicitly.
  See https://docs.pytest.org/en/stable/deprecations.html#pytest-importorskip-default-behavior-regarding-importerror
    pytest.importorskip("broken_mod")

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 skipped, 1 warning in 0.01s
```
```
[9.1.0] exit=1
0: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<frozen importlib._bootstrap>:1387: in _gcd_import
    ???
<frozen importlib._bootstrap>:1360: in _find_and_load
    ???
<frozen importlib._bootstrap>:1331: in _find_and_load_unlocked
    ???
<frozen importlib._bootstrap>:935: in _load_unlocked
    ???
<frozen importlib._bootstrap_external>:995: in exec_module
    ???
<frozen importlib._bootstrap>:488: in _call_with_frames_removed
    ???
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

>   raise ImportError('dependency is broken')
E   ImportError: dependency is broken

broken_mod.py:1: ImportError
=========================== short test summary info ============================
FAILED test_it.py::test_it - ImportError: dependency is broken
1 failed in 0.05s


Traceback (most recent call last):
  File "<tmp>/probe-z1q9lq9q/probe.py", line 26, in <module>
    assert result.returncode == 0, f"expected success, got {result.returncode}"
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: expected success, got 1
```
</details>

### B02 — mark-on-fixture-is-hard-error  [changelog_gap_in_deprecations]

- public API: `pytest.fixture / pytest.mark`
- 9.0.3: Applying a mark to a fixture (e.g. @pytest.mark.usefixtures under @pytest.fixture) only emits a PytestRemovedIn9Warning; with -W default the fixture is created and the test passes (exit 0).
- 9.1.0: Applying a mark to a fixture raises fail('Marks cannot be applied to fixtures') at decoration time, so the module fails to import and the run exits non-zero.
- model changelog_check: deprecations-page-only: "Applying a mark to a fixture function" (.. versionremoved:: 9.0)
- doc judge: changelog quote verified=False «»; deprecations quote verified=True «Now pytest will issue a warning when it encounters this problem, and will raise an error in the future versions.»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/mark/structures.py store_mark warns MARKED_FIXTURE, and src/_pytest/fixtures.py FixtureFunctionMarker.__call__ warns when the function has pytestmark. B: both places call fail('Marks cannot be applied to fixtures') instead of warning.

```
[9.0.3] exit=0
.                                                                        [100%]
=============================== warnings summary ===============================
../../../../../subq-contextmax/changelie/.venvs/venv-9.0.3/lib/python3.12/site-packages/_pytest/fixtures.py:1399
  <repo>/.venvs/venv-9.0.3/lib/python3.12/site-packages/_pytest/fixtures.py:1399: PytestRemovedIn9Warning: Marks applied to fixtures have no effect
  See docs: https://docs.pytest.org/en/stable/deprecations.html#applying-a-mark-to-a-fixture-function
    return fixture_marker(fixture_function)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 passed, 1 warning in 0.01s
```
```
[9.1.0] exit=1
============================= ERRORS ====================================
_________________________ ERROR collecting test_it.py __________________________
test_it.py:4: in <module>
    @pytest.fixture
     ^^^^^^^^^^^^^^
<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/_pytest/fixtures.py:1527: in fixture
    return fixture_marker(fixture_function)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/_pytest/fixtures.py:1364: in __call__
    fail(
E   Failed: Marks cannot be applied to fixtures.
E   See docs: https://docs.pytest.org/en/stable/deprecations.html#applying-a-mark-to-a-fixture-function
=========================== short test summary info ============================
ERROR test_it.py - Failed: Marks cannot be applied to fixtures.
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.23s


Traceback (most recent call last):
  File "<tmp>/probe-d7hpfnqe/probe.py", line 30, in <module>
    assert result.returncode == 0, f"expected success, got {result.returncode}"
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: expected success, got 2
```
</details>

### B03 — warns-callable-form-forwards-match  [verified_undocumented_divergence]

- public API: `pytest.warns`
- 9.0.3: pytest.warns(ExpectedWarning, func, match=...) ignores match for the callable form: match is consumed by warns() and func is called with no arguments, so the test passes (exit 0).
- 9.1.0: match is only consumed in the context-manager form; in the callable form it stays in **kwargs and is forwarded to func, so func(match=...) raises TypeError and the test fails (exit non-zero).
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/recwarn.py warns(expected_warning, *args, match=None, **kwargs) has match as keyword-only; the callable branch does `func = args[0]` and `func(*args[1:], **kwargs)` while constructing WarningsChecker without match. B: same function has `func` as a parameter, pops match from kwargs only inside `if func is None and not args:`, and the callable branch does `func(*args, **kwargs)`.

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.02s
```
```
[9.1.0] exit=1
F                                                                        [100%]
=================================== FAILURES ===================================
___________________________________ test_it ____________________________________

E   TypeError: emit() got an unexpected keyword argument 'match'
All traceback entries are hidden. Pass `--full-trace` to see hidden and internal frames.

During handling of the above exception, another exception occurred:

    def test_it():
>       pytest.warns(UserWarning, emit, match="hello")
E       Failed: DID NOT WARN. No warnings of type (<class 'UserWarning'>,) were emitted.
E        Emitted warnings: [].

test_it.py:9: Failed
=========================== short test summary info ============================
FAILED test_it.py::test_it - Failed: DID NOT WARN. No warnings of type (<clas...
1 failed in 0.03s


Traceback (most recent call last):
  File "<tmp>/probe-3sgf9xyb/probe.py", line 29, in <module>
    assert result.returncode == 0, f"expected success, got {result.returncode}"
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: expected success, got 1
```
</details>

### B04 — fixturenames-closure-order  [verified_undocumented_divergence]

- public API: `pytest.FixtureRequest.fixturenames`
- 9.0.3: For test(b, request) where fixture b depends on a, request.fixturenames is ["b", "request", "a"]: getfixtureclosure starts from all initial names and appends dependencies at the end.
- 9.1.0: Same test yields request.fixturenames == ["b", "a", "request"]: the closure is a DFS over dependencies, so a is visited before the later initial name request.
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/fixtures.py FixtureManager.getfixtureclosure sets `fixturenames_closure = list(initialnames)` and process_argname() appends dependencies to that list. B: getfixtureclosure is built on traverse_fixture_closure(), a generator that yields each argname and immediately recurses into its dependencies. The updated testing/example_scripts/fixtures/test_getfixturevalue_dynamic.py asserts the new order.

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.1.0] exit=1
F                                                                        [100%]
=================================== FAILURES ===================================
___________________________________ test_it ____________________________________

b = None, request = <FixtureRequest for <Function test_it>>

    def test_it(b, request):
>       assert request.fixturenames == ["b", "request", "a"]
E       AssertionError: assert ['b', 'a', 'request'] == ['b', 'request', 'a']
E         
E         At index 1 diff: 'a' != 'request'
E         Use -v to get more diff

test_it.py:13: AssertionError
=========================== short test summary info ============================
FAILED test_it.py::test_it - AssertionError: assert ['b', 'a', 'request'] == ...
1 failed in 0.05s


Traceback (most recent call last):
  File "<tmp>/probe-i37dlyvk/probe.py", line 33, in <module>
    assert result.returncode == 0, f"expected success, got {result.returncode}"
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: expected success, got 1
```
</details>

### B05 — sync-test-async-fixture-is-error  [verified_undocumented_divergence]

- public API: `pytest.fixture (async fixture requested by sync test)`
- 9.0.3: A synchronous test requesting an async fixture only gets a PytestRemovedIn9Warning; with -W default the coroutine is cached as the fixture value and the test passes (exit 0).
- 9.1.0: The same test fails during setup: call_fixture_func calls fail(..., pytrace=False) for an async fixture in a sync test, so the run exits non-zero.
- model changelog_check: deprecations-page-only: "sync test depending on async fixture" (.. versionremoved:: 9.0)
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/fixtures.py call_fixture_func warns PytestRemovedIn9Warning when is_async_function(fixturefunc). B: the same branch calls fail("'...' requested an async fixture ..., with no plugin or hook that handled it. This is an error, as pytest does not natively support it.", pytrace=False).

```
[9.0.3] exit=0
_it
  <repo>/.venvs/venv-9.0.3/lib/python3.12/site-packages/_pytest/fixtures.py:1188: PytestRemovedIn9Warning: 'test_it' requested an async fixture 'fix', with no plugin or hook that handled it. This is usually an error, as pytest does not natively support it. This will turn into an error in pytest 9.
  See: https://docs.pytest.org/en/stable/deprecations.html#sync-test-depending-on-async-fixture
    warnings.warn(

test_it.py::test_it
  <repo>/.venvs/venv-9.0.3/lib/python3.12/site-packages/_pytest/runner.py:147: RuntimeWarning: coroutine 'fix' was never awaited
    item.funcargs = None  # type: ignore[attr-defined]
  Enable tracemalloc to get traceback where the object was allocated.
  See https://docs.pytest.org/en/stable/how-to/capture-warnings.html#resource-warnings for more info.

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 passed, 2 warnings in 0.02s
```
```
[9.1.0] exit=1
E                                                                        [100%]
==================================== ERRORS ====================================
__________________________ ERROR at setup of test_it ___________________________
'test_it' requested an async fixture 'fix', with no plugin or hook that handled it. This is an error, as pytest does not natively support it.
See: https://docs.pytest.org/en/stable/deprecations.html#sync-test-depending-on-async-fixture
=========================== short test summary info ============================
ERROR test_it.py::test_it - Failed: 'test_it' requested an async fixture 'fix...
1 error in 0.01s


Traceback (most recent call last):
  File "<tmp>/probe-p5r744hm/probe.py", line 29, in <module>
    assert result.returncode == 0, f"expected success, got {result.returncode}"
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: expected success, got 1
```
</details>

### B06 — pytest-removed-in-9-warning-removed  [griffe_catchable]

- public API: `pytest.PytestRemovedIn9Warning`
- 9.0.3: pytest.PytestRemovedIn9Warning exists as a public warning class, so a test that catches it with pytest.warns passes (exit 0).
- 9.1.0: The class was removed from _pytest.warning_types and from pytest's namespace/__all__, so referencing pytest.PytestRemovedIn9Warning raises AttributeError at import (exit non-zero).
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/warning_types.py defines PytestRemovedIn9Warning and src/pytest/__init__.py imports/exports it. B: both the class and the export are deleted (the warnings plugin now only references PytestRemovedIn10Warning, commented out in src/_pytest/warnings.py).

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.1.0] exit=1
F                                                                        [100%]
=================================== FAILURES ===================================
___________________________________ test_it ____________________________________

    def test_it():
>       with pytest.warns(pytest.PytestRemovedIn9Warning):
                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       AttributeError: module 'pytest' has no attribute 'PytestRemovedIn9Warning'. Did you mean: 'PytestRemovedIn10Warning'?

test_it.py:6: AttributeError
=========================== short test summary info ============================
FAILED test_it.py::test_it - AttributeError: module 'pytest' has no attribute...
1 failed in 0.03s


Traceback (most recent call last):
  File "<tmp>/probe-4n2n1d92/probe.py", line 27, in <module>
    assert result.returncode == 0, f"expected success, got {result.returncode}"
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: expected success, got 1
```
</details>
