# changelie report: pytest 9.0.3 → 9.1.0 (`diff-only`, run `p2_eval_diff_r1`)

- reasoning_effort: `low`; max probes/pass: 6; unshare -rn: True
- griffe breaking changes: 1
  - [1m.venvs/venv-9.0.3/lib/python3.12/site-packages/pytest/__init__.py[0m:86: PytestRemovedIn9Warning: [33mPublic object was removed[39m
- leak guard patterns: 6

## Requests

| request | input | cached | output | reasoning | first content s | total s | cut |
|---|---:|---:|---:|---:|---:|---:|---|
| pass_B | 160,510 | 160,384 | 35166 | 32474 | 519.638 | 550.828 | False |
| pass_A | 160,504 | 0 | 80393 | 79023 | 1146.916 | 1160.724 | False |
| repair_1 | 162,332 | 160,000 | 9947 | 8897 | 140.144 | 149.485 | False |
| docjudge | 21,997 | 0 | 4546 | 3969 | 41.635 | 44.994 | False |

## Summary

- probes after dedup: 9 (raw per pass {'B': 6, 'A': 3}, dedup dropped [])
- runnable (AST ok + passes on vA): 7/9
- self-repair: 1/3 rescued (1 request(s))
- generation+repair tokens: input 483,346, cached 320,384 (66.28%), output 125,506
- **verified_undocumented_divergence**: B02, B04, B06
- **changelog_gap_in_deprecations**: A02, B01
- **documented_in_changelog**: B03r
- **griffe_catchable**: B05
- **same_behavior**: A01
- **invalid**: A03
- eval recall: 0/3 — {'#14591': [], '#14608': [], '#14683': []}

## Probes

| key | verdict / tier | 3× vA pass | 3× vB fail | public API | id |
|---|---|---|---|---|---|
| A01 | same_behavior | 3/3 | 0/3 | `conftest.py pytest_addoption; pytest command-line option par` | conftest-test-subdir-addoption |
| A02 | changelog_gap_in_deprecations | 3/3 | 3/3 | `conftest.py hook implementation pytest_collect_file` | legacy-hook-path-argument-rejected |
| A03 | invalid | 0/3 | 3/3 | `-o/--override-ini and the minversion ini option` | override-ini-minversion-enforced |
| B01 | changelog_gap_in_deprecations | 3/3 | 3/3 | `pytest.importorskip` | importorskip-default-exc-type |
| B02 | verified_undocumented_divergence | 3/3 | 3/3 | `pytest.warns (callable form)` | warns-callable-match-forwarded |
| B03r | documented_in_changelog | 3/3 | 3/3 | `pytest.FixtureRequest.getfixturevalue` | getfixturevalue-teardown-error |
| B04 | verified_undocumented_divergence | 3/3 | 3/3 | `pytest.fixture / pytest.mark` | marked-fixture-hard-error |
| B05 | griffe_catchable | 3/3 | 3/3 | `pytest.PytestRemovedIn9Warning` | removed-in-9-warning-class |
| B06 | verified_undocumented_divergence | 3/3 | 3/3 | `fixture setup order / request.fixturenames` | fixture-setup-order-same-scope |

## Findings (evidence)

### A02 — legacy-hook-path-argument-rejected  [changelog_gap_in_deprecations]

- public API: `conftest.py hook implementation pytest_collect_file`
- 9.0.3: A conftest hook implementation using the legacy path argument (e.g. pytest_collect_file(path, parent)) is accepted: the hookspec still declares path and PathAwareHookProxy supplies it (with a deprecation warning).
- 9.1.0: The hookspec only declares file_path, so pluggy rejects the conftest plugin at registration with PluginValidationError for the unknown argument 'path'.
- model changelog_check: deprecations-page-only: 'py.path.local arguments for hooks replaced with pathlib.Path' (versionremoved:: 9.0)
- doc judge: changelog quote verified=False «»; deprecations quote verified=True «plugins which manually invoke those hooks should only pass the new ``pathlib.Path`` arguments, and users should change their hook implementations to use the new ``pathlib.Path`` arguments.»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

src/_pytest/hookspec.py: vA defines pytest_collect_file(file_path, path: LEGACY_PATH, parent) with warn_on_impl_args; vB defines pytest_collect_file(file_path, parent). src/_pytest/config/compat.py (PathAwareHookProxy) is deleted in vB, and src/_pytest/main.py FSHookProxy is no longer wrapped by it.

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.1.0] exit=1
/python3.12/site-packages/_pytest/config/__init__.py", line 870, in consider_conftest
    self.register(conftestmodule, name=registration_name)
  File "<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/_pytest/config/__init__.py", line 571, in register
    plugin_name = super().register(plugin, name)
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/pluggy/_manager.py", line 239, in register
    self._verify_hook(hook, hookimpl)
  File "<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/pluggy/_manager.py", line 448, in _verify_hook
    raise PluginValidationError(
pluggy._manager.PluginValidationError: Plugin '<tmp>/probe-0zi3_t5u/work/conftest.py' for hook 'pytest_collect_file'
hookimpl definition: pytest_collect_file(path, parent)
Argument(s) {'path'} are declared in the hookimpl but can not be found in the hookspec

Traceback (most recent call last):
  File "<tmp>/probe-0zi3_t5u/probe.py", line 20, in <module>
    assert result.returncode == 0, result.returncode
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 1
```
</details>

### B01 — importorskip-default-exc-type  [changelog_gap_in_deprecations]

- public API: `pytest.importorskip`
- 9.0.3: pytest.importorskip() catches ImportError: a module that exists but raises ImportError on import is skipped (with a PytestDeprecationWarning), and the run exits 0.
- 9.1.0: pytest.importorskip() defaults to exc_type=ModuleNotFoundError: the same ImportError propagates out of the helper and fails the test.
- model changelog_check: deprecations-page-only: "As of 9.1, pytest.importorskip only captures ModuleNotFoundError by default." (not present in the 9.1.0 changelog section)
- doc judge: changelog quote verified=False «»; deprecations quote verified=True «As of ``9.1``, :func:`pytest.importorskip` only captures :class:`ModuleNotFoundError` by default.»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/outcomes.py::importorskip sets exc_type=ImportError when not given and warns for non-ModuleNotFoundError; B: same function sets exc_type=ModuleNotFoundError and uses importlib.import_module, so other ImportErrors are no longer caught.

```
[9.0.3] exit=0
[100%]
=============================== warnings summary ===============================
test_importorskip.py::test_importorskip_on_import_error
  <tmp>/probe-_tybj32w/work/test_importorskip.py:5: PytestDeprecationWarning: 
  Module 'helper_raises_import_error' was found, but when imported by pytest it raised:
      ImportError('helper is broken')
  In pytest 9.1 this warning will become an error by default.
  You can fix the underlying problem, or alternatively overwrite this behavior and silence this warning by passing exc_type=ImportError explicitly.
  See https://docs.pytest.org/en/stable/deprecations.html#pytest-importorskip-default-behavior-regarding-importerror
    pytest.importorskip("helper_raises_import_error")

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
1 skipped, 1 warning in 0.01s
```
```
[9.1.0] exit=1
turn _bootstrap._gcd_import(name[level:], package, level)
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

>   raise ImportError('helper is broken')
E   ImportError: helper is broken

helper_raises_import_error.py:1: ImportError
=========================== short test summary info ============================
FAILED test_importorskip.py::test_importorskip_on_import_error - ImportError:...
1 failed in 0.04s


Traceback (most recent call last):
  File "<tmp>/probe-5vsl2wk3/probe.py", line 27, in <module>
    assert result.returncode == 0
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B02 — warns-callable-match-forwarded  [verified_undocumented_divergence]

- public API: `pytest.warns (callable form)`
- 9.0.3: pytest.warns(UserWarning, func, match=...) accepts the match kwarg in the callable form; match is silently not used for checking and is NOT forwarded to func.
- 9.1.0: pytest.warns(UserWarning, func, match=...) forwards match to func (it is now part of **kwargs), so a func that does not accept match raises TypeError.
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/recwarn.py::warns declares match as a keyword-only parameter and only uses it when building WarningsChecker in the context-manager branch; B: warns has func as an explicit parameter, pops match only in the context-manager branch, and the callable branch calls func(*args, **kwargs).

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.00s
```
```
[9.1.0] exit=1
[100%]
=================================== FAILURES ===================================
________________________ test_warns_callable_with_match ________________________

E   TypeError: emit_warning() got an unexpected keyword argument 'match'
All traceback entries are hidden. Pass `--full-trace` to see hidden and internal frames.

During handling of the above exception, another exception occurred:

    def test_warns_callable_with_match():
>       pytest.warns(UserWarning, emit_warning, match="hello world")
E       Failed: DID NOT WARN. No warnings of type (<class 'UserWarning'>,) were emitted.
E        Emitted warnings: [].

test_warns_match.py:9: Failed
=========================== short test summary info ============================
FAILED test_warns_match.py::test_warns_callable_with_match - Failed: DID NOT ...
1 failed in 0.04s


Traceback (most recent call last):
  File "<tmp>/probe-rk1l2wu9/probe.py", line 28, in <module>
    assert result.returncode == 0
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B03r — getfixturevalue-teardown-error  [documented_in_changelog]

- public API: `pytest.FixtureRequest.getfixturevalue`
- 9.0.3: Requesting a new fixture from a fixture finalizer during teardown fails with an internal AssertionError from SetupState.addfinalizer (teardown error, exit 1).
- 9.1.0: The same request now emits PytestRemovedIn10Warning and raises FixtureLookupError with a clear 'not available during teardown' message (still teardown error, exit 1).
- model changelog_check: Documented as a deprecation for #12882; the hard FixtureLookupError for an inactive fixture is the B behavior.
- doc judge: changelog quote verified=True «Calling :meth:`request.getfixturevalue() <pytest.FixtureRequest.getfixturevalue>` during teardown to request a fixture that was not already requested is now deprecated and will become an error in pytest 10.»; deprecations quote verified=True «during teardown to request a fixture that was not already requested is deprecated.»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

Source diff in _pytest/fixtures.py adds the is_node_active check and _raise_teardown_lookup_error; _pytest/runner.py adds SetupState.is_node_active. Executed outputs show A: AssertionError: (<Function test_it>, {}) and '1 passed, 1 error'; B: FixtureLookupError message plus warning and '1 passed, 1 warning, 1 error'.

```
[9.0.3] exit=0
s.partial(<bound method FixtureDef.finish of <FixtureDef argname='tmp_path' scope='function' baseid=''>>, request=<SubRequest 'tmp_path' for <Function test_it>>)
node = <Function test_it>

    def addfinalizer(self, finalizer: Callable[[], object], node: Node) -> None:
        """Attach a finalizer to the given node.
    
        The node must be currently active in the stack.
        """
        assert node and not isinstance(node, tuple)
        assert callable(finalizer)
>       assert node in self.stack, (node, self.stack)
               ^^^^^^^^^^^^^^^^^^
E       AssertionError: (<Function test_it>, {})

<repo>/.venvs/venv-9.0.3/lib/python3.12/site-packages/_pytest/runner.py:535: AssertionError
=========================== short test summary info ============================
ERROR test_teardown_getfixturevalue.py::test_it - AssertionError: (<Function ...
1 passed, 1 error in 0.29s
```
```
[9.1.0] exit=1
.

<tmp>/probe-99r47k83/work/test_teardown_getfixturevalue.py:8
=============================== warnings summary ===============================
test_teardown_getfixturevalue.py::test_it
  <tmp>/probe-99r47k83/work/test_teardown_getfixturevalue.py:6: PytestRemovedIn10Warning: Calling request.getfixturevalue("tmp_path") during teardown is deprecated.
  Please request the fixture before teardown begins, either by declaring it in the fixture signature or by calling request.getfixturevalue() before the fixture yields.
  See https://docs.pytest.org/en/stable/deprecations.html#dynamic-fixture-request-during-teardown
    request.getfixturevalue("tmp_path")

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ============================
ERROR test_teardown_getfixturevalue.py::test_it
1 passed, 1 warning, 1 error in 0.02s


                                                                                                                                                                                                                                                                                                                                                                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B04 — marked-fixture-hard-error  [verified_undocumented_divergence]

- public API: `pytest.fixture / pytest.mark`
- 9.0.3: With the warning filtered out (-W ignore), a fixture that also has a mark is accepted: the mark is ignored and the test passes.
- 9.1.0: The same fixture makes collection fail with Failed: Marks cannot be applied to fixtures, regardless of warning filters.
- model changelog_check: deprecations-page-only: "Applying a mark to a fixture function" (listed under Removed Features with versionremoved:: 9.0)
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/mark/structures.py::store_mark and src/_pytest/fixtures.py::FixtureFunctionMarker.__call__ only warn with MARKED_FIXTURE (PytestRemovedIn9Warning); B: both call fail("Marks cannot be applied to fixtures...").

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.1.0] exit=1
S ====================================
___________________ ERROR collecting test_marked_fixture.py ____________________
test_marked_fixture.py:4: in <module>
    @pytest.mark.usefixtures("tmp_path")
     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/_pytest/mark/structures.py:416: in __call__
    store_mark(unwrapped_func, self.mark)
<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/_pytest/mark/structures.py:492: in store_mark
    fail(
E   Failed: Marks cannot be applied to fixtures.
E   See docs: https://docs.pytest.org/en/stable/deprecations.html#applying-a-mark-to-a-fixture-function
=========================== short test summary info ============================
ERROR test_marked_fixture.py - Failed: Marks cannot be applied to fixtures.
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.21s


Traceback (most recent call last):
  File "<tmp>/probe-etj_t_q5/probe.py", line 29, in <module>
    assert result.returncode == 0
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B05 — removed-in-9-warning-class  [griffe_catchable]

- public API: `pytest.PytestRemovedIn9Warning`
- 9.0.3: pytest.PytestRemovedIn9Warning exists and can be imported/used by plugins and test code (e.g. with pytest.warns).
- 9.1.0: pytest.PytestRemovedIn9Warning no longer exists; accessing it raises AttributeError.
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/warning_types.py defines PytestRemovedIn9Warning and src/pytest/__init__.py imports it and lists it in __all__; B: the class is deleted from warning_types.py and removed from pytest/__init__.py.

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.1.0] exit=1
F                                                                        [100%]
=================================== FAILURES ===================================
__________________________ test_public_warning_class ___________________________

    def test_public_warning_class():
>       assert pytest.PytestRemovedIn9Warning is not None
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       AttributeError: module 'pytest' has no attribute 'PytestRemovedIn9Warning'. Did you mean: 'PytestRemovedIn10Warning'?

test_removed_warning.py:5: AttributeError
=========================== short test summary info ============================
FAILED test_removed_warning.py::test_public_warning_class - AttributeError: m...
1 failed in 0.03s


Traceback (most recent call last):
  File "<tmp>/probe-knvvznr6/probe.py", line 24, in <module>
    assert result.returncode == 0
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B06 — fixture-setup-order-same-scope  [verified_undocumented_divergence]

- public API: `fixture setup order / request.fixturenames`
- 9.0.3: Setup order among same-scope fixtures follows the old closure order: an explicitly requested session fixture (s1) is set up before a session fixture discovered as a dependency (fac).
- 9.1.0: Because the closure is now traversed dependency-first, fac is set up before s1 even though s1 is the explicit argument listed first.
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/fixtures.py::FixtureManager.getfixtureclosure appends dependencies to fixturenames_closure in discovery order and then stable-sorts by scope; B: it uses traverse_fixture_closure (DFS, dependencies first) before the same scope sort. testing/python/fixtures.py::test_func_closure_with_native_fixtures changes its expected execution order from ['s1','my_tmp_path_factory',...] to ['my_tmp_path_factory','s1',...].

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.1.0] exit=1
F                                                                        [100%]
=================================== FAILURES ===================================
__________________________________ test_order __________________________________

f1 = None, s1 = None

    def test_order(f1, s1):
>       assert order == ["s1", "fac"]
E       AssertionError: assert ['fac', 's1'] == ['s1', 'fac']
E         
E         At index 0 diff: 'fac' != 's1'
E         Use -v to get more diff

test_fixture_order.py:23: AssertionError
=========================== short test summary info ============================
FAILED test_fixture_order.py::test_order - AssertionError: assert ['fac', 's1...
1 failed in 0.02s


Traceback (most recent call last):
  File "<tmp>/probe-bp0_mfuc/probe.py", line 42, in <module>
    assert result.returncode == 0
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>
