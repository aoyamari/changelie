# changelie report: pytest 9.0.3 → 9.1.0 (`full`, run `p2_eval_full_r1`)

- reasoning_effort: `low`; max probes/pass: 6; unshare -rn: True
- griffe breaking changes: 1
  - [1m.venvs/venv-9.0.3/lib/python3.12/site-packages/pytest/__init__.py[0m:86: PytestRemovedIn9Warning: [33mPublic object was removed[39m
- leak guard patterns: 6

## Requests

| request | input | cached | output | reasoning | first content s | total s | cut |
|---|---:|---:|---:|---:|---:|---:|---|
| warm | 1,771,110 | 0 | 32 | 29 | 47.664 | 47.68 | False |
| pass_B | 1,771,781 | 1,771,648 | 47449 | 45221 | 703.573 | 726.649 | False |
| pass_A | 1,771,775 | 1,771,008 | 51815 | 49062 | 766.663 | 797.708 | False |
| docjudge | 24,207 | 0 | 8648 | 7957 | 124.669 | 133.856 | False |

## Summary

- probes after dedup: 9 (raw per pass {'B': 4, 'A': 5}, dedup dropped [])
- runnable (AST ok + passes on vA): 9/9
- self-repair: 0/0 rescued (0 request(s))
- generation+repair tokens: input 3,543,556, cached 3,542,656 (99.97%), output 99,264
- **verified_undocumented_divergence**: A03, A04, B02, B03
- **changelog_gap_in_deprecations**: A05, B01
- **documented_in_changelog**: A01, A02
- **griffe_catchable**: B04
- eval recall: 1/3 — {'#14591': [], '#14608': [], '#14683': ['A04']}

## Probes

| key | verdict / tier | 3× vA pass | 3× vB fail | public API | id |
|---|---|---|---|---|---|
| A01 | documented_in_changelog | 3/3 | 3/3 | `pytest --strict-markers via addopts / -o in addopts` | addopts-o-overrides-now-applied |
| A02 | documented_in_changelog | 3/3 | 3/3 | `pytest -V` | dash-V-runs-tests-vs-prints-version |
| A03 | verified_undocumented_divergence | 3/3 | 3/3 | `pytest --rootdir with conftest.py outside rootdir` | testpaths-outside-rootdir-conftest-scope |
| A04 | verified_undocumented_divergence | 3/3 | 3/3 | `pytest --pyargs with a conftest.py at rootdir` | pyargs-loses-rootdir-conftest-fixtures |
| A05 | changelog_gap_in_deprecations | 3/3 | 3/3 | `pytest hook implementations with legacy path arguments` | legacy-path-hook-arg-removed |
| B01 | changelog_gap_in_deprecations | 3/3 | 3/3 | `pytest.importorskip` | importorskip-default-exc-type |
| B02 | verified_undocumented_divergence | 3/3 | 3/3 | `pytest.FixtureRequest.fixturenames` | fixturenames-closure-order |
| B03 | verified_undocumented_divergence | 3/3 | 3/3 | `pytest.warns` | warns-func-match-forwarded |
| B04 | griffe_catchable | 3/3 | 3/3 | `pytest.PytestRemovedIn9Warning` | removed-in-9-warning-class |

## Findings (evidence)

### A01 — addopts-o-overrides-now-applied  [documented_in_changelog]

- public API: `pytest --strict-markers via addopts / -o in addopts`
- 9.0.3: --strict-markers (and any -o override) placed in ini addopts is ignored: MarkGenerator reads strict_markers from Config.getini(), which still returns the value determined before addopts were prepended, so an unknown mark only warns and the test passes.
- 9.1.0: Config.parse re-applies parse_override_ini(known_args_namespace.override_ini) into _inicfg and clears _inicache, so strict_markers is True and the unknown mark fails collection.
- model changelog_check: documented: #14442 ("Fixed a regression in pytest 9.0 where --strict-markers and --strict-config specified through addopts were silently ignored")
- doc judge: changelog quote verified=True «Fixed a regression in pytest 9.0 where :option:`--strict-markers` and :option:`--strict-config` specified through :confval:`addopts` were silently ignored.»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/config/__init__.py Config.parse calls determine_setup (which applies the first parse's ns.override_ini) before prepending getini('addopts'); the second parse sets namespace.override_ini but self._inicfg is never updated; src/_pytest/mark/structures.py MarkGenerator.__getattr__ reads config.getini('strict_markers') and falls back to strict=False. B: Config.parse does `if overrides := parse_override_ini(self.known_args_namespace.override_ini): self._inicfg.update(overrides); self._inicache.clear()` right after the second parse.

```
[9.0.3] exit=0
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.0.3, pluggy-1.7.0
rootdir: <tmp>/probe-234hjg0u/work
configfile: pytest.ini
collected 1 item

test_unknown_marker.py .                                                 [100%]

=============================== warnings summary ===============================
test_unknown_marker.py:3
  <tmp>/probe-234hjg0u/work/test_unknown_marker.py:3: PytestUnknownMarkWarning: Unknown pytest.mark.not_registered_marker - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
    @pytest.mark.not_registered_marker

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
========================= 1 passed, 1 warning in 0.01s =========================
```
```
[9.1.0] exit=1
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.1.0, pluggy-1.7.0
rootdir: <tmp>/probe-0egj_0ab/work
configfile: pytest.ini
collected 0 items / 1 error

==================================== ERRORS ====================================
___________________ ERROR collecting test_unknown_marker.py ____________________
'not_registered_marker' not found in `markers` configuration option
=========================== short test summary info ============================
ERROR test_unknown_marker.py - Failed: 'not_registered_marker' not found in `...
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
=============================== 1 error in 0.26s ===============================


ered_marker' not found in `markers` configuration option\n=========================== short test summary info ============================\nERROR test_unknown_marker.py - Failed: 'not_registered_marker' not found in `...\n!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!\n=============================== 1 error in 0.26s ===============================\n", stderr='')
```
</details>

### A02 — dash-V-runs-tests-vs-prints-version  [documented_in_changelog]

- public API: `pytest -V`
- 9.0.3: -V is only a count option: main() early-returns for a single --version but not for -V, so pytest runs the test session (here a failing test, exit code 1).
- 9.1.0: main() treats -V like --version (count('--version') + count('-V') == 1), prints 'pytest <version>' and exits 0 without collecting anything.
- model changelog_check: documented: #14381 ("Fixed -V (short form of --version) to properly display the current version")
- doc judge: changelog quote verified=True «Fixed ``-V`` (short form of ``--version``) to properly display the current version.»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/config/__init__.py main() checks `new_args.count("--version") == 1` only; src/_pytest/helpconfig.py pytest_cmdline_main only special-cases config.option.version > 1. B: main() checks `(new_args.count("--version") + new_args.count("-V")) == 1` and returns ExitCode.OK after writing the version; helpconfig registers ("-V", "--version").

```
[9.0.3] exit=0
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.0.3, pluggy-1.7.0
rootdir: <tmp>/probe-9z2k4vqa/work
collected 1 item

test_failing.py F                                                        [100%]

=================================== FAILURES ===================================
_________________________________ test_failing _________________________________

    def test_failing():
>       assert False
E       assert False

test_failing.py:2: AssertionError
=========================== short test summary info ============================
FAILED test_failing.py::test_failing - assert False
============================== 1 failed in 0.03s ===============================
```
```
[9.1.0] exit=1
pytest 9.1.0


Traceback (most recent call last):
  File "<tmp>/probe-mqmb7xa8/probe.py", line 16, in <module>
    assert result.returncode == 1, result
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: CompletedProcess(args=['<repo>/.venvs/venv-9.1.0/bin/python', '-m', 'pytest', '-p', 'no:cacheprovider', '-V'], returncode=0, stdout='pytest 9.1.0\n', stderr='')
```
</details>

### A03 — testpaths-outside-rootdir-conftest-scope  [verified_undocumented_divergence]

- public API: `pytest --rootdir with conftest.py outside rootdir`
- 9.0.3: A conftest.py found outside rootdir (tests/sdk/inner) is registered with nodeid '' and its fixtures become globally visible, so a test in the sibling tests/sdk directory can request inner_fix.
- 9.1.0: The conftest is parsed against the collected Directory node, whose nodeid is tests/sdk/inner, so inner_fix is not visible to tests/sdk/test_outer.py and the test errors.
- model changelog_check: documented: #14004 ("Fixed conftest.py fixture scoping when testpaths points outside of the rootdir")
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/fixtures.py FixtureManager.pytest_plugin_registered computes str(conftestpath.parent.relative_to(rootpath)); for /proj/tests/sdk/inner with rootpath /proj/sdk this raises ValueError and nodeid stays '' so parsefactories registers baseid ''. B: the plugin is queued in _pending_conftests and parsed in pytest_make_collect_report with the Directory node; src/_pytest/nodes.py FSCollector.__init__ falls back to _check_initialpaths_for_relpath, giving 'tests/sdk/inner'.

```
[9.0.3] exit=0
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.0.3, pluggy-1.7.0
rootdir: <tmp>/probe-qcui8z1c/work/sdk
collected 1 item

sdk/tests/sdk/test_outer.py .                                            [100%]

============================== 1 passed in 0.04s ===============================
```
```
[9.1.0] exit=1
00%]

==================================== ERRORS ====================================
_________________________ ERROR at setup of test_outer _________________________
file <tmp>/probe-tax1ql6_/work/tests/sdk/test_outer.py, line 1
  def test_outer(inner_fix):
E       fixture 'inner_fix' not found
>       available fixtures: capfd, capfdbinary, caplog, capsys, capsysbinary, capteesys, doctest_namespace, monkeypatch, outer, pytestconfig, record_property, record_testsuite_property, record_xml_attribute, recwarn, subtests, tmp_path, tmp_path_factory, tmpdir, tmpdir_factory
>       use 'pytest --fixtures [testpath]' for help on them.

<tmp>/probe-tax1ql6_/work/tests/sdk/test_outer.py:1
=========================== short test summary info ============================
ERROR sdk/tests/sdk/test_outer.py::test_outer
=============================== 1 error in 0.04s ===============================


ests, tmp_path, tmp_path_factory, tmpdir, tmpdir_factory\n>       use 'pytest --fixtures [testpath]' for help on them.\n\n<tmp>/probe-tax1ql6_/work/tests/sdk/test_outer.py:1\n=========================== short test summary info ============================\nERROR sdk/tests/sdk/test_outer.py::test_outer\n=============================== 1 error in 0.04s ===============================\n", stderr='')
```
</details>

### A04 — pyargs-loses-rootdir-conftest-fixtures  [verified_undocumented_divergence]

- public API: `pytest --pyargs with a conftest.py at rootdir`
- 9.0.3: A conftest.py at the rootdir registers its fixtures globally (nodeid ''), so tests collected via --pyargs can use them.
- 9.1.0: The rootdir conftest is left in FixtureManager._pending_conftests because no Directory collector is created for the rootdir during --pyargs collection, so its fixtures are never registered and the test errors with "fixture 'root_fixture' not found".
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 0, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 0}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/fixtures.py FixtureManager.pytest_plugin_registered derives nodeid from conftestpath.parent.relative_to(rootpath) and keeps '' on ValueError, then parsefactories registers baseid ''. B: the same hook only stores the plugin in _pending_conftests; pytest_make_collect_report parses it only when a Directory with that exact path is collected; src/_pytest/main.py Session.collect for --pyargs only creates directories for module-name ancestors (/proj/pkg, /proj/pkg/sub), never rootdir /proj, and FixtureManager.pytest_collection_finish clears the pending entry.

```
[9.0.3] exit=0
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.0.3, pluggy-1.7.0
rootdir: <tmp>/probe-67yl3q4l/work
configfile: pytest.ini
collected 1 item

pkg/sub/test_it.py .                                                     [100%]

============================== 1 passed in 0.03s ===============================
```
```
[9.1.0] exit=1
[100%]

==================================== ERRORS ====================================
__________________________ ERROR at setup of test_it ___________________________
file <tmp>/probe-bpnqigpn/work/pkg/sub/test_it.py, line 1
  def test_it(root_fixture):
E       fixture 'root_fixture' not found
>       available fixtures: capfd, capfdbinary, caplog, capsys, capsysbinary, capteesys, doctest_namespace, monkeypatch, pytestconfig, record_property, record_testsuite_property, record_xml_attribute, recwarn, subtests, tmp_path, tmp_path_factory, tmpdir, tmpdir_factory
>       use 'pytest --fixtures [testpath]' for help on them.

<tmp>/probe-bpnqigpn/work/pkg/sub/test_it.py:1
=========================== short test summary info ============================
ERROR pkg/sub/test_it.py::test_it
=============================== 1 error in 0.01s ===============================


te, recwarn, subtests, tmp_path, tmp_path_factory, tmpdir, tmpdir_factory\n>       use 'pytest --fixtures [testpath]' for help on them.\n\n<tmp>/probe-bpnqigpn/work/pkg/sub/test_it.py:1\n=========================== short test summary info ============================\nERROR pkg/sub/test_it.py::test_it\n=============================== 1 error in 0.01s ===============================\n", stderr='')
```
</details>

### A05 — legacy-path-hook-arg-removed  [changelog_gap_in_deprecations]

- public API: `pytest hook implementations with legacy path arguments`
- 9.0.3: A conftest hook implementation using the legacy startdir argument is accepted (with a PytestRemovedIn9Warning that -W ignore silences) and runs, because the hookspec declares warn_on_impl_args and Config.hook is a PathAwareHookProxy that injects startdir.
- 9.1.0: The hookspec only declares start_path and Config.hook is the raw pluggy relay, so pluggy rejects the implementation at registration ("Argument(s) {'startdir'} ..."), and the run aborts before any test executes.
- model changelog_check: deprecations-page-only: "py.path.local arguments for hooks replaced with pathlib.Path" (versionremoved 9.0/9.1)
- doc judge: changelog quote verified=False «»; deprecations quote verified=True «The accompanying ``py.path.local`` based paths have been deprecated: plugins which manually invoke those hooks should only pass the new ``pathlib.Path`` arguments, and users should change their hook implementations to use the new ``pathlib.Path`` arguments.»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/hookspec.py pytest_report_header(start_path, startdir) with warn_on_impl_args; src/_pytest/config/compat.py PathAwareHookProxy.fixed_hook pops startdir/start_path and supplies both; Config.__init__ sets self.hook = PathAwareHookProxy(...). B: hookspec.py declares pytest_report_header(config, start_path) only, src/_pytest/config/compat.py is gone and Config.__init__ sets self.hook = self.pluginmanager.hook, so pluggy's PytestPluginManager.register validation fails.

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.1.0] exit=1
2/site-packages/_pytest/config/__init__.py", line 870, in consider_conftest
    self.register(conftestmodule, name=registration_name)
  File "<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/_pytest/config/__init__.py", line 571, in register
    plugin_name = super().register(plugin, name)
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/pluggy/_manager.py", line 239, in register
    self._verify_hook(hook, hookimpl)
  File "<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/pluggy/_manager.py", line 448, in _verify_hook
    raise PluginValidationError(
pluggy._manager.PluginValidationError: Plugin '<tmp>/probe-08v4igkc/work/conftest.py' for hook 'pytest_report_header'
hookimpl definition: pytest_report_header(config, startdir)
Argument(s) {'startdir'} are declared in the hookimpl but can not be found in the hookspec

v-9.1.0/lib/python3.12/site-packages/pluggy/_manager.py", line 448, in _verify_hook\n    raise PluginValidationError(\npluggy._manager.PluginValidationError: Plugin \'<tmp>/probe-08v4igkc/work/conftest.py\' for hook \'pytest_report_header\'\nhookimpl definition: pytest_report_header(config, startdir)\nArgument(s) {\'startdir\'} are declared in the hookimpl but can not be found in the hookspec\n')
```
</details>

### B01 — importorskip-default-exc-type  [changelog_gap_in_deprecations]

- public API: `pytest.importorskip`
- 9.0.3: By default pytest.importorskip() catches any ImportError raised while importing the module and skips the test (a PytestDeprecationWarning is emitted about the future change).
- 9.1.0: By default pytest.importorskip() only catches ModuleNotFoundError; a module that is found but raises ImportError during import now propagates and fails the test.
- model changelog_check: deprecations-page-only: As of 9.1, pytest.importorskip only captures ModuleNotFoundError by default. If you want to preserve the previous behavior and skip on other ImportError exceptions during import, pass exc_type=ImportError explicitly.
- doc judge: changelog quote verified=False «»; deprecations quote verified=True «As of ``9.1``, :func:`pytest.importorskip` only captures :class:`ModuleNotFoundError` by default.»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A src/_pytest/outcomes.py importorskip(): `if exc_type is None: exc_type = ImportError; warn_on_import_error = True`. B src/_pytest/outcomes.py importorskip(): `if exc_type is None: exc_type = ModuleNotFoundError` (no warning path anymore), and B's docstring says the default is ModuleNotFoundError. B doc/en/deprecations.rst (import-or-skip-import-error) marks this `.. versionremoved:: 9.1`.

```
[9.0.3] exit=0
s                                                                        [100%]
=============================== warnings summary ===============================
test_importorskip.py::test_uses_importorskip
  <tmp>/probe-4c8x6w4v/work/test_importorskip.py:5: PytestDeprecationWarning: 
  Module 'module_with_import_error' was found, but when imported by pytest it raised:
      ImportError('broken dependency')
  In pytest 9.1 this warning will become an error by default.
  You can fix the underlying problem, or alternatively overwrite this behavior and silence this warning by passing exc_type=ImportError explicitly.
  See https://docs.pytest.org/en/stable/deprecations.html#pytest-importorskip-default-behavior-regarding-importerror
    pytest.importorskip("module_with_import_error")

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

>   raise ImportError('broken dependency')
E   ImportError: broken dependency

module_with_import_error.py:1: ImportError
=========================== short test summary info ============================
FAILED test_importorskip.py::test_uses_importorskip - ImportError: broken dep...
1 failed in 0.09s


 _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ \n\n>   raise ImportError(\'broken dependency\')\nE   ImportError: broken dependency\n\nmodule_with_import_error.py:1: ImportError\n=========================== short test summary info ============================\nFAILED test_importorskip.py::test_uses_importorskip - ImportError: broken dep...\n1 failed in 0.09s\n', stderr='')
```
</details>

### B02 — fixturenames-closure-order  [verified_undocumented_divergence]

- public API: `pytest.FixtureRequest.fixturenames`
- 9.0.3: request.fixturenames starts with all initial fixture names in the requested order and only then appends transitively discovered fixture names, e.g. for test(request, x, y) with x depending on z it is ['request', 'x', 'y', 'z'].
- 9.1.0: request.fixturenames reflects a depth-first traversal of the fixture closure, interleaving dependencies right after their dependents, e.g. ['request', 'x', 'z', 'y'].
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A src/_pytest/fixtures.py FixtureManager.getfixtureclosure(): `fixturenames_closure = list(initialnames)` then `process_argname` appends each dependency, finally `fixturenames_closure.sort(key=sort_by_scope, reverse=True)`. B src/_pytest/fixtures.py getfixtureclosure() now does `fixturenames_closure = sorted(traverse_fixture_closure(initialnames, getfixturedefs=...), key=sort_by_scope, reverse=True)` using the new `traverse_fixture_closure` DFS helper. The repo's own example script testing/example_scripts/fixtures/test_getfixturevalue_dynamic.py asserts `['b', 'request', 'a', 'dynamic']` in A but `['b', 'a', 'request', 'dynamic']` in B; testing/python/fixtures.py::test_func_closure_with_native_fixtures asserts different orders in A and B.

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.02s
```
```
[9.1.0] exit=1
___________________________ test_fixturenames _______________________________

request = <FixtureRequest for <Function test_fixturenames>>, x = None, y = None

    def test_fixturenames(request, x, y):
        print("fixturenames:", request.fixturenames)
>       assert request.fixturenames == ["request", "x", "y", "z"], request.fixturenames
E       AssertionError: ['request', 'x', 'z', 'y']
E       assert ['request', 'x', 'z', 'y'] == ['request', 'x', 'y', 'z']
E         
E         At index 2 diff: 'z' != 'y'
E         Use -v to get more diff

test_fixturenames_order.py:18: AssertionError
----------------------------- Captured stdout call -----------------------------
fixturenames: ['request', 'x', 'z', 'y']
=========================== short test summary info ============================
FAILED test_fixturenames_order.py::test_fixturenames - AssertionError: ['requ...
1 failed in 0.03s


-v to get more diff\n\ntest_fixturenames_order.py:18: AssertionError\n----------------------------- Captured stdout call -----------------------------\nfixturenames: [\'request\', \'x\', \'z\', \'y\']\n=========================== short test summary info ============================\nFAILED test_fixturenames_order.py::test_fixturenames - AssertionError: [\'requ...\n1 failed in 0.03s\n', stderr='')
```
</details>

### B03 — warns-func-match-forwarded  [verified_undocumented_divergence]

- public API: `pytest.warns`
- 9.0.3: When pytest.warns(Expected, func, match=...) is used in function form, `match` is consumed by warns itself (a keyword-only parameter) and is not forwarded to func.
- 9.1.0: `match` is only popped from kwargs in the context-manager form (func is None); in the function form it stays in **kwargs and is forwarded to func, so func is called as func(match=...).
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A src/_pytest/recwarn.py warns(): `def warns(expected_warning=Warning, *args, match=None, **kwargs)` and the function branch does `return func(*args[1:], **kwargs)` (match never reaches func). B src/_pytest/recwarn.py warns(): `def warns(expected_warning=Warning, func=None, *args, **kwargs)` with `match = kwargs.pop("match", None)` only inside `if func is None and not args:`; the else branch does `return func(*args, **kwargs)`.

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.1.0] exit=1
ILURES ===================================
________________________ test_warns_function_with_match ________________________

E   TypeError: emit_warning() got an unexpected keyword argument 'match'
All traceback entries are hidden. Pass `--full-trace` to see hidden and internal frames.

During handling of the above exception, another exception occurred:

    def test_warns_function_with_match():
>       assert pytest.warns(UserWarning, emit_warning, match="hello warning") == 42
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT WARN. No warnings of type (<class 'UserWarning'>,) were emitted.
E        Emitted warnings: [].

test_warns_func_match.py:11: Failed
=========================== short test summary info ============================
FAILED test_warns_func_match.py::test_warns_function_with_match - Failed: DID...
1 failed in 0.03s


^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\nE       Failed: DID NOT WARN. No warnings of type (<class \'UserWarning\'>,) were emitted.\nE        Emitted warnings: [].\n\ntest_warns_func_match.py:11: Failed\n=========================== short test summary info ============================\nFAILED test_warns_func_match.py::test_warns_function_with_match - Failed: DID...\n1 failed in 0.03s\n', stderr='')
```
</details>

### B04 — removed-in-9-warning-class  [griffe_catchable]

- public API: `pytest.PytestRemovedIn9Warning`
- 9.0.3: pytest.PytestRemovedIn9Warning is a public warning class exported from pytest (listed in pytest.__all__), usable in imports and in -W/filterwarnings specs.
- 9.1.0: The class no longer exists; only PytestRemovedIn10Warning remains. Referencing pytest.PytestRemovedIn9Warning raises AttributeError, and a -W/filterwarnings spec using it fails to parse the category.
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A src/_pytest/warning_types.py defines `class PytestRemovedIn9Warning(PytestDeprecationWarning)` and src/pytest/__init__.py imports it and lists it in `__all__`. B src/_pytest/warning_types.py only defines PytestRemovedIn10Warning, and src/pytest/__init__.py no longer imports PytestRemovedIn9Warning. B src/_pytest/config/__init__.py _resolve_warning_category() does getattr on the pytest module, so the missing attribute turns into a UsageError when parsing -W.

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.1.0] exit=1
ERROR: while parsing the following warning configuration:

  error::pytest.PytestRemovedIn9Warning

This error occurred:

Traceback (most recent call last):
  File "<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/_pytest/config/__init__.py", line 2170, in parse_warning_filter
    category: type[Warning] = _resolve_warning_category(category_)
                              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/_pytest/config/__init__.py", line 2218, in _resolve_warning_category
    cat = getattr(m, klass)
          ^^^^^^^^^^^^^^^^^
AttributeError: module 'pytest' has no attribute 'PytestRemovedIn9Warning'. Did you mean: 'PytestRemovedIn10Warning'?



tegory_)\n                              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File "<repo>/.venvs/venv-9.1.0/lib/python3.12/site-packages/_pytest/config/__init__.py", line 2218, in _resolve_warning_category\n    cat = getattr(m, klass)\n          ^^^^^^^^^^^^^^^^^\nAttributeError: module \'pytest\' has no attribute \'PytestRemovedIn9Warning\'. Did you mean: \'PytestRemovedIn10Warning\'?\n\n\n')
```
</details>
