# changelie report: pytest 9.0.3 → 9.1.0 (`full`, run `p2_eval_full_r2`)

- reasoning_effort: `low`; max probes/pass: 6; unshare -rn: True
- griffe breaking changes: 1
  - [1m.venvs/venv-9.0.3/lib/python3.12/site-packages/pytest/__init__.py[0m:86: PytestRemovedIn9Warning: [33mPublic object was removed[39m
- leak guard patterns: 6

## Requests

| request | input | cached | output | reasoning | first content s | total s | cut |
|---|---:|---:|---:|---:|---:|---:|---|
| warm | 1,771,110 | 1,771,008 | 226 | 223 | 14.289 | 14.289 | False |
| pass_B | 1,771,781 | 1,771,776 | 42792 | 40147 | 589.022 | 613.275 | False |
| pass_A | 1,771,775 | 1,771,648 | 72955 | 70687 | 1110.313 | 1137.208 | False |
| repair_1 | 1,772,049 | 1,771,008 | 814 | 217 | 12.485 | 17.885 | False |
| docjudge | 23,340 | 0 | 4308 | 3726 | 44.505 | 47.539 | False |

## Summary

- probes after dedup: 10 (raw per pass {'B': 6, 'A': 4}, dedup dropped [])
- runnable (AST ok + passes on vA): 9/10
- self-repair: 0/1 rescued (1 request(s))
- generation+repair tokens: input 5,315,605, cached 5,314,432 (99.98%), output 116,561
- **verified_undocumented_divergence**: A02, A03, A04, B04, B05
- **changelog_gap_in_deprecations**: B01
- **documented_in_changelog**: B02, B03
- **griffe_catchable**: A01
- **invalid**: B06
- eval recall: 2/3 — {'#14591': ['A03'], '#14608': [], '#14683': ['A02']}

## Probes

| key | verdict / tier | 3× vA pass | 3× vB fail | public API | id |
|---|---|---|---|---|---|
| A01 | griffe_catchable | 3/3 | 3/3 | `pytest.PytestRemovedIn9Warning / filterwarnings warning cate` | removed-in-9-warning-class |
| A02 | verified_undocumented_divergence | 3/3 | 3/3 | `conftest.py fixtures / --pyargs` | rootdir-conftest-fixture-lost-with-pyargs |
| A03 | verified_undocumented_divergence | 3/3 | 3/3 | `@pytest.mark.parametrize(indirect=True) with parametrized fi` | indirect-parametrize-on-parametrized-fixture |
| A04 | verified_undocumented_divergence | 3/3 | 3/3 | `--report-chars command-line option` | report-chars-option-conflict |
| B01 | changelog_gap_in_deprecations | 3/3 | 3/3 | `pytest.importorskip` | importorskip_import_error |
| B02 | documented_in_changelog | 3/3 | 3/3 | `caplog fixture / pytest logging capture` | caplog_nonpropagating_logger |
| B03 | documented_in_changelog | 3/3 | 3/3 | `--fixtures-per-test` | fixtures_per_test_direct_param |
| B04 | verified_undocumented_divergence | 3/3 | 3/3 | `FixtureRequest.fixturenames` | request_fixturenames_order |
| B05 | verified_undocumented_divergence | 3/3 | 3/3 | `pytest.warns` | warns_function_form_match_forwarded |
| B06 | invalid | 0/3 | 3/3 | `pytest.mark.parametrize on staticmethod/classmethod` | mark_on_staticmethod |

## Findings (evidence)

### A01 — removed-in-9-warning-class  [griffe_catchable]

- public API: `pytest.PytestRemovedIn9Warning / filterwarnings warning categories`
- 9.0.3: pytest.PytestRemovedIn9Warning is a public warning class, so a project configuring `filterwarnings = error::pytest.PytestRemovedIn9Warning` starts normally and passes.
- 9.1.0: The class is gone; resolving the same warning-filter category raises pytest.UsageError and the run exits with the usage-error code.
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/warning_types.py defines PytestRemovedIn9Warning and src/pytest/__init__.py exports it. B: it is replaced by PytestRemovedIn10Warning. In both versions src/_pytest/config/__init__.py::_resolve_warning_category does getattr(importlib.import_module('pytest'), klass), and parse_warning_filter converts any non-ImportError into UsageError, so the identical ini filter now aborts startup in B.

```
[9.0.3] exit=0
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.0.3, pluggy-1.7.0
rootdir: <tmp>/probe-xuuy83t0/work
configfile: pytest.ini
collected 1 item

test_ok.py .                                                             [100%]

============================== 1 passed in 0.01s ===============================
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



Traceback (most recent call last):
  File "<tmp>/probe-8ud4kv6z/probe.py", line 33, in <module>
    assert result.returncode == 0, f"returncode={result.returncode}"
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: returncode=4
```
</details>

### A02 — rootdir-conftest-fixture-lost-with-pyargs  [verified_undocumented_divergence]

- public API: `conftest.py fixtures / --pyargs`
- 9.0.3: Fixtures from a conftest.py at rootdir are registered as soon as the conftest is loaded, so a test collected through --pyargs can use them even though the conftest's Directory is not part of the collection tree.
- 9.1.0: Conftest fixtures are deferred in FixtureManager._pending_conftests until their Directory is collected; with --pyargs the rootdir Directory is never collected, pending conftests are discarded at collection finish, and the fixture is reported missing.
- model changelog_check: undocumented: #14004 describes parsing conftest fixtures during Directory collection, but not losing them when the conftest directory is never collected (e.g. --pyargs)
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 0, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 0}

<details><summary>evidence + vA/vB output</summary>

B: src/_pytest/fixtures.py FixtureManager.pytest_plugin_registered only queues conftest modules; pytest_make_collect_report pops only collector.path; pytest_collection_finish clears the rest; _flush_pending_conftests_to_session only flushes dirs outside rootpath. src/_pytest/main.py Session.collect for module_name arguments builds paths solely from the import hierarchy, so rootdir's Directory is skipped. A parses the conftest immediately in pytest_plugin_registered.

```
[9.0.3] exit=0
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.0.3, pluggy-1.7.0
rootdir: <tmp>/probe-ykrym8vs/work
configfile: pytest.ini
collected 1 item

src/pkg/test_it.py .                                                     [100%]

============================== 1 passed in 0.01s ===============================
```
```
[9.1.0] exit=1
[100%]

==================================== ERRORS ====================================
__________________________ ERROR at setup of test_it ___________________________
file <tmp>/probe-ne4nncpa/work/src/pkg/test_it.py, line 2
  def test_it(root_fix):
E       fixture 'root_fix' not found
>       available fixtures: capfd, capfdbinary, caplog, capsys, capsysbinary, capteesys, doctest_namespace, monkeypatch, pytestconfig, record_property, record_testsuite_property, record_xml_attribute, recwarn, subtests, tmp_path, tmp_path_factory, tmpdir, tmpdir_factory
>       use 'pytest --fixtures [testpath]' for help on them.

<tmp>/probe-ne4nncpa/work/src/pkg/test_it.py:2
=========================== short test summary info ============================
ERROR src/pkg/test_it.py::test_it
=============================== 1 error in 0.01s ===============================


Traceback (most recent call last):
  File "<tmp>/probe-ne4nncpa/probe.py", line 62, in <module>
    assert result.returncode == 0, f"returncode={result.returncode}"
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: returncode=1
```
</details>

### A03 — indirect-parametrize-on-parametrized-fixture  [verified_undocumented_divergence]

- public API: `@pytest.mark.parametrize(indirect=True) with parametrized fixtures`
- 9.0.3: If a test parametrizes a fixture indirectly, the parametrize mark takes precedence: the fixture's own params are not expanded and the test runs once per mark value.
- 9.1.0: The mark-precedence guard is gone; the parametrized fixture is still expanded in FixtureManager.pytest_generate_tests, and the second parametrization of the same argument raises CollectError (duplicate parametrization).
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 0, 'parent': 1}, '#14608': {'fix': 0, 'parent': 0}, '#14683': {'fix': 0, 'parent': 0}}
- later releases (exit code): {'9.1.1': 0, '9.2.0': 0}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/fixtures.py FixtureManager.pytest_generate_tests contains `if any(argname in get_parametrize_mark_argnames(mark) ...): continue`. B: that guard was removed; it relies on DirectParamFixtureDef, but src/_pytest/python.py Metafunc.parametrize creates that pseudo fixture only for indirect=False. With indirect=True the real FixtureDef(params=[1,2]) is visited and metafunc.parametrize is called again; CallSpec2.setmulti raises `duplicate parametrization of 'x'`.

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.1.0] exit=1
==================================== ERRORS ====================================
______________________ ERROR collecting test_indirect.py _______________________
test_indirect.py::test_x: duplicate parametrization of 'x'
=========================== short test summary info ============================
ERROR test_indirect.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.36s


Traceback (most recent call last):
  File "<tmp>/probe-se6vjtjc/probe.py", line 29, in <module>
    assert result.returncode == 0, f"returncode={result.returncode}"
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: returncode=2
```
</details>

### A04 — report-chars-option-conflict  [verified_undocumented_divergence]

- public API: `--report-chars command-line option`
- 9.0.3: A project conftest can define a --report-chars option because core only registers the short -r option.
- 9.1.0: Core now registers -r together with --report-chars, so argparse raises a conflicting option string when the conftest adds the same long option, aborting the run.
- model changelog_check: undocumented: #14023 only announces the new --report-chars option
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/terminal.py pytest_addoption registers only '-r'. B: it registers '-r', '--report-chars'. In both, src/_pytest/config/argparsing.py OptionGroup._addoption_inner forwards the option strings to the same argparse parser, which rejects a duplicate long option.

```
[9.0.3] exit=0
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.0.3, pluggy-1.7.0
rootdir: <tmp>/probe-7jy0n_fc/work
collected 1 item

test_ok.py .                                                             [100%]

============================== 1 passed in 0.02s ===============================
```
```
[9.1.0] exit=1
inner
    action = self._arggroup.add_argument(*opts, **attrs)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.12/argparse.py", line 1507, in add_argument
    return self._add_action(action)
           ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.12/argparse.py", line 1709, in _add_action
    action = super(_ArgumentGroup, self)._add_action(action)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.12/argparse.py", line 1521, in _add_action
    self._check_conflict(action)
  File "/usr/lib/python3.12/argparse.py", line 1658, in _check_conflict
    conflict_handler(action, confl_optionals)
  File "/usr/lib/python3.12/argparse.py", line 1667, in _handle_conflict_error
    raise ArgumentError(action, message % conflict_string)
argparse.ArgumentError: argument --report-chars: conflicting option string: --report-chars

Traceback (most recent call last):
  File "<tmp>/probe-82zj1bpx/probe.py", line 36, in <module>
    assert result.returncode == 0, f"returncode={result.returncode}"
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: returncode=1
```
</details>

### B01 — importorskip_import_error  [changelog_gap_in_deprecations]

- public API: `pytest.importorskip`
- 9.0.3: pytest.importorskip('bad_module') skips the test (exit 0) when the module exists but raises a plain ImportError while being imported; only a PytestDeprecationWarning is emitted.
- 9.1.0: pytest.importorskip catches only ModuleNotFoundError by default, so the ImportError raised by the module propagates and the test fails (exit 1) unless exc_type=ImportError is passed.
- model changelog_check: deprecations-page-only: pytest.importorskip only captures ModuleNotFoundError by default (deprecations.rst, versionremoved 9.1)
- doc judge: changelog quote verified=False «»; deprecations quote verified=True «As of ``9.1``, :func:`pytest.importorskip` only captures :class:`ModuleNotFoundError` by default.»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

outcomes.py::importorskip: vA sets exc_type = ImportError when not given (and warns PytestDeprecationWarning), vB sets exc_type = ModuleNotFoundError, so `except exc_type` no longer swallows a plain ImportError raised while importing the module. The deprecations page records this as versionremoved 9.1.

```
[9.0.3] exit=0
llected 1 item

test_importorskip.py s                                                   [100%]

=============================== warnings summary ===============================
test_importorskip.py::test_it
  <tmp>/probe-0w93y0wk/work/test_importorskip.py:5: PytestDeprecationWarning: 
  Module 'bad_module' was found, but when imported by pytest it raised:
      ImportError()
  In pytest 9.1 this warning will become an error by default.
  You can fix the underlying problem, or alternatively overwrite this behavior and silence this warning by passing exc_type=ImportError explicitly.
  See https://docs.pytest.org/en/stable/deprecations.html#pytest-importorskip-default-behavior-regarding-importerror
    pytest.importorskip('bad_module')

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================== 1 skipped, 1 warning in 0.02s =========================
```
```
[9.1.0] exit=1
mport_module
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

>   raise ImportError()
E   ImportError

bad_module.py:1: ImportError
=========================== short test summary info ============================
FAILED test_importorskip.py::test_it - ImportError
============================== 1 failed in 0.03s ===============================


Traceback (most recent call last):
  File "<tmp>/probe-b18r0bcq/probe.py", line 22, in <module>
    assert result.returncode == 0
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B02 — caplog_nonpropagating_logger  [documented_in_changelog]

- public API: `caplog fixture / pytest logging capture`
- 9.0.3: Records emitted by a logger with propagate=False are not captured by the caplog fixture (its handler is only attached to the root logger).
- 9.1.0: catching_logs attaches the capture handler to every non-propagating logger too, so caplog.text contains records from loggers with propagate=False.
- model changelog_check: documented: #3697 Logging capture now works for non-propagating loggers
- doc judge: changelog quote verified=True «Logging capture now works for non-propagating loggers.»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

logging.py::catching_logs: vA __enter__ only adds the handler to the root logger; vB also iterates logging.getLogger().manager.loggerDict and adds the handler to every non-propagating Logger (tracked in attached_loggers and removed in __exit__).

```
[9.0.3] exit=0
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.0.3, pluggy-1.7.0
rootdir: <tmp>/probe-mj1dl4tp/work
collected 1 item

test_nonprop.py .                                                        [100%]

============================== 1 passed in 0.02s ===============================
```
```
[9.1.0] exit=1
Fixture object at 0x7d5f810702c0>

    def test_it(caplog):
        caplog.set_level(logging.INFO)
        logger.info('hello from non-propagating logger')
>       assert 'hello from non-propagating logger' not in caplog.text
E       AssertionError: assert 'hello from ...ating logger' not in 'INFO     no...ing logger\n'
E         
E         'hello from non-propagating logger' is contained here:
E           rop.py:10 hello from non-propagating logger

test_nonprop.py:11: AssertionError
------------------------------ Captured log call -------------------------------
INFO     nonpropagating_logger:test_nonprop.py:10 hello from non-propagating logger
=========================== short test summary info ============================
FAILED test_nonprop.py::test_it - AssertionError: assert 'hello from ...ating...
============================== 1 failed in 0.03s ===============================


Traceback (most recent call last):
  File "<tmp>/probe-bkoya37r/probe.py", line 26, in <module>
    assert result.returncode == 0
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B03 — fixtures_per_test_direct_param  [documented_in_changelog]

- public API: `--fixtures-per-test`
- 9.0.3: pytest --fixtures-per-test lists the pseudo fixture created for a direct parametrize argument (prints 'fixtures used by test_pseudo_fixture' and 'x -- ...').
- 9.1.0: Direct-parametrize pseudo fixtures are filtered out of --fixtures-per-test, so nothing is printed for a test whose only fixture is a direct parameter.
- model changelog_check: documented: #11295 Improved output of --fixtures-per-test by excluding internal-implementation fixtures generated by @pytest.mark.parametrize
- doc judge: changelog quote verified=True «Improved output of ``--fixtures-per-test`` by excluding internal-implementation fixtures generated by ``@pytest.mark.parametrize`` and similar.»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

fixtures.py::_show_fixtures_per_test: vA writes every entry of FuncFixtureInfo.name2fixturedefs, and Metafunc.parametrize registers a pseudo FixtureDef for each direct parameter in that dict; vB's _get_fixtures_per_test filters out DirectParamFixtureDef instances (python.py::DirectParamFixtureDef).

```
[9.0.3] exit=0
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.0.3, pluggy-1.7.0
rootdir: <tmp>/probe-z3dka39n/work
collected 1 item

------------------- fixtures used by test_pseudo_fixture[1] --------------------
--------------------------- (test_direct_param.py:6) ---------------------------
x -- .../_pytest/python.py:1159
    no docstring available

============================ no tests ran in 0.02s =============================
```
```
[9.1.0] exit=1
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.1.0, pluggy-1.7.0
rootdir: <tmp>/probe-dmwh867m/work
collected 1 item

============================ no tests ran in 0.01s =============================


Traceback (most recent call last):
  File "<tmp>/probe-dmwh867m/probe.py", line 23, in <module>
    assert 'fixtures used by test_pseudo_fixture' in result.stdout
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B04 — request_fixturenames_order  [verified_undocumented_divergence]

- public API: `FixtureRequest.fixturenames`
- 9.0.3: request.fixturenames lists the statically requested fixture 'request' before fixtures that are pulled in as dependencies of an argument (order: b, request, a, ...).
- 9.1.0: The static closure is built by a DFS traversal, so dependency fixtures come before 'request' (order: b, a, request, ...).
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

fixtures.py::getfixtureclosure: vA starts from list(initialnames) so 'request' is already present before processing 'b' appends its dependency 'a' (['b','request','a']); vB uses traverse_fixture_closure (DFS yielding b, a, request) and then sorts by scope. All are function-scoped, so the stable sort keeps the different orders. A's example_scripts/fixtures/test_getfixturevalue_dynamic.py asserts ['b','request','a','dynamic'], B's asserts ['b','a','request','dynamic'].

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.1.0] exit=1
est = <FixtureRequest for <Function test_order>>

    def test_order(b, request):
        names = request.fixturenames
>       assert names.index('request') < names.index('a'), names
E       AssertionError: ['b', 'a', 'request', 'dynamic']
E       assert 2 < 1
E        +  where 2 = <built-in method index of list object at 0x718e42324400>('request')
E        +    where <built-in method index of list object at 0x718e42324400> = ['b', 'a', 'request', 'dynamic'].index
E        +  and   1 = <built-in method index of list object at 0x718e42324400>('a')
E        +    where <built-in method index of list object at 0x718e42324400> = ['b', 'a', 'request', 'dynamic'].index

test_fixturenames_order.py:22: AssertionError
=========================== short test summary info ============================
FAILED test_fixturenames_order.py::test_order - AssertionError: ['b', 'a', 'r...
1 failed in 0.02s


Traceback (most recent call last):
  File "<tmp>/probe-sqqk02mk/probe.py", line 37, in <module>
    assert result.returncode == 0
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B05 — warns_function_form_match_forwarded  [verified_undocumented_divergence]

- public API: `pytest.warns`
- 9.0.3: pytest.warns(W, func, match=...) consumes match as a keyword-only option of warns, so func() is called without it (and the match filter is not applied in the function form).
- 9.1.0: match is no longer a named parameter of warns; it stays in **kwargs and is forwarded to func, so func receives match=... as an argument.
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»
- attribution: {'#14591': {'fix': 1, 'parent': 1}, '#14608': {'fix': 1, 'parent': 1}, '#14683': {'fix': 1, 'parent': 1}}
- later releases (exit code): {'9.1.1': 1, '9.2.0': 1}

<details><summary>evidence + vA/vB output</summary>

recwarn.py::warns: vA signature is `warns(expected_warning, *args, match=None, **kwargs)`; vB is `warns(expected_warning, func=None, *args, **kwargs)` and only pops match from kwargs in the context-manager branch (`if func is None and not args`). In the function branch vB does `return func(*args, **kwargs)`. vB's deprecated_call does the same forwarding in `return func(*args, **kwargs)`.

```
[9.0.3] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.1.0] exit=1
F                                                                        [100%]
=================================== FAILURES ===================================
_______________________ test_warns_forwards_match_kwarg ________________________

    def test_warns_forwards_match_kwarg():
        result = pytest.warns(UserWarning, my_func, match='hello')
>       assert result == 'not forwarded', result
E       AssertionError: hello
E       assert 'hello' == 'not forwarded'
E         
E         - not forwarded
E         + hello

test_warns_match.py:14: AssertionError
=========================== short test summary info ============================
FAILED test_warns_match.py::test_warns_forwards_match_kwarg - AssertionError:...
1 failed in 0.03s


Traceback (most recent call last):
  File "<tmp>/probe-_8r8mjl4/probe.py", line 29, in <module>
    assert result.returncode == 0
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>
