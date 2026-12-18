# changelie report: pytest 9.1.1 → 9.2.0 (`full`, run `p2_live_full`)

- reasoning_effort: `low`; max probes/pass: 6; unshare -rn: True
- griffe breaking changes: 0
- leak guard patterns: 0

## Requests

| request | input | cached | output | reasoning | first content s | total s | cut |
|---|---:|---:|---:|---:|---:|---:|---|
| warm | 1,885,692 | 0 | 249 | 246 | 52.893 | 53.277 | False |
| pass_A | 1,886,357 | 1,885,568 | 53047 | 50381 | 768.241 | 796.536 | False |
| pass_B | 1,886,363 | 1,886,208 | 93141 | 89891 | 1291.064 | 1328.813 | False |
| docjudge | 27,524 | 0 | 6803 | 5939 | 58.35 | 63.527 | False |

## Summary

- probes after dedup: 11 (raw per pass {'A': 5, 'B': 6}, dedup dropped [])
- runnable (AST ok + passes on vA): 11/11
- self-repair: 0/0 rescued (0 request(s))
- generation+repair tokens: input 3,772,720, cached 3,771,776 (99.97%), output 146,188
- **verified_undocumented_divergence**: A01, A02, B01, B02, B03, B06
- **documented_in_changelog**: A03, A04, A05, B04, B05

## Probes

| key | verdict / tier | 3× vA pass | 3× vB fail | public API | id |
|---|---|---|---|---|---|
| A01 | verified_undocumented_divergence | 3/3 | 3/3 | ``pytest -k` command line option` | keyword-selection-ignores-underscore-attributes |
| A02 | verified_undocumented_divergence | 3/3 | 3/3 | ``pytest.HookRecorder.matchreport` (pytester plugin)` | pytester-matchreport-drops-parametrized-segment |
| A03 | documented_in_changelog | 3/3 | 3/3 | ``pytest -c/--config-file` command line option` | config-file-unsupported-format |
| A04 | documented_in_changelog | 3/3 | 3/3 | ``pytest -m` with `--strict-markers`` | mark-expression-validates-unknown-markers-in-strict-mode |
| A05 | documented_in_changelog | 3/3 | 3/3 | ``pytest.Parser.addoption` (plugin API), used from conftest.p` | custom-option-implicit-dest-conflict-crashes |
| B01 | verified_undocumented_divergence | 3/3 | 3/3 | `--lf / --ff / --stepwise / --nf (last-failed cache) and test` | last-failed-cache-nodeid-roundtrip |
| B02 | verified_undocumented_divergence | 3/3 | 3/3 | `pytest.approx` | approx-eager-tolerance-validation |
| B03 | verified_undocumented_divergence | 3/3 | 3/3 | `-k keyword expression` | keyword-expression-ignores-private-function-attributes |
| B04 | documented_in_changelog | 3/3 | 3/3 | `pytest.mark.parametrize / pytest.Metafunc.parametrize` | metafunc-parametrize-keyword-only |
| B05 | documented_in_changelog | 3/3 | 3/3 | `console_output_style ini option` | console-output-style-invalid-value |
| B06 | verified_undocumented_divergence | 3/3 | 3/3 | `pytester / HookRecorder.matchreport (pytest testing API)` | pytester-matchreport-param-id |

## Findings (evidence)

### A01 — keyword-selection-ignores-underscore-attributes  [verified_undocumented_divergence]

- public API: ``pytest -k` command line option`
- 9.1.1: -k matches every name stored in the test function's __dict__, including underscore-prefixed ones, so `-k _slow` selects a test that has `test_one._slow = True` and the run passes.
- 9.2.0: -k skips function attributes whose name starts with '_', so `-k _slow` matches nothing; all tests are deselected and the run exits with NO_TESTS_COLLECTED (5).
- model changelog_check: documented: #4569 "-k no longer matches attributes that end up in a test function's __dict__ without being meant as keywords" (underscore-prefixed attributes are not explicitly mentioned)
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

A: `_pytest/mark/__init__.py::KeywordMatcher.from_item` does `mapped_names.update(function_obj.__dict__)` over all attributes. B: the same method filters every attribute through `_is_matchable_function_attribute` (`return not name.startswith('_') and name not in IGNORED_FUNCTION_ATTRIBUTES`), defined in `_pytest/mark/__init__.py`, so `_slow` is dropped from the matcher's name set.

```
[9.1.1] exit=0
.                                                                        [100%]
1 passed, 1 deselected in 0.01s
```
```
[9.2.0] exit=1
2 deselected in 0.00s


Traceback (most recent call last):
  File "<tmp>/probe-p72ajc4o/probe.py", line 30, in <module>
    assert result.returncode == 0, result.returncode
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 5
```
</details>

### A02 — pytester-matchreport-drops-parametrized-segment  [verified_undocumented_divergence]

- public API: ``pytest.HookRecorder.matchreport` (pytester plugin)`
- 9.1.1: HookRecorder.matchreport() matches against each '::'-separated segment of the string nodeid, so the fully parametrized segment `test_x[1]` is found.
- 9.2.0: matchreport() matches against the structured NodeId path and names, and NodeId.parse strips the `[...]` parametrization into `params`, so `test_x[1]` never matches and matchreport raises ValueError.
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

A: `_pytest/pytester.py::HookRecorder.matchreport` -> `if not inamepart or inamepart in rep.nodeid.split("::")`. B: same method -> `inamepart in (rep.id.path, *rep.id.names)`, where `rep.id` is a `_pytest.nodeid.NodeId` parsed by `NodeId.parse` (`path, sep, tail = nodeid.partition("::")` then `name_part.partition("[")`), so `names == ("test_x",)` and `params == "1"`; neither equals `test_x[1]`.

```
[9.1.1] exit=0
.                                                                        [100%]
1 passed in 0.11s
```
```
[9.2.0] exit=1
: "
                "no test reports at all!"
            )
E           ValueError: could not find test report matching 'test_x[1]': no test reports at all!

<repo>/.venvs/venv-9.2.0/lib/python3.12/site-packages/_pytest/pytester.py:374: ValueError
----------------------------- Captured stdout call -----------------------------
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: /tmp/pytest-of-root/pytest-9/test_matchreport_with_param0
collected 2 items

test_inner.py ..                                                         [100%]

============================== 2 passed in 0.01s ===============================
=========================== short test summary info ============================
FAILED test_pytester_matchreport.py::test_matchreport_with_param - ValueError...
1 failed in 0.18s


Traceback (most recent call last):
  File "<tmp>/probe-o1__gbza/probe.py", line 42, in <module>
    assert result.returncode == 0, result.returncode
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 1
```
</details>

### A03 — config-file-unsupported-format  [documented_in_changelog]

- public API: ``pytest -c/--config-file` command line option`
- 9.1.1: `-c` with an existing file whose suffix pytest does not know (here `.txt`) is silently ignored: the session runs with an empty ini config and the test passes.
- 9.2.0: `-c` with an existing file of unsupported format is a UsageError: `determine_setup` raises before collection and the process exits with USAGE_ERROR (4).
- model changelog_check: documented: #14716
- doc judge: changelog quote verified=True «:option:`-c` now raises a usage error for a path that does not exist, is a directory, or is in a format pytest has no loader for. Such paths were previously either ignored or reported as an unhandled ``FileNotFoundError``.»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

A: `_pytest/config/findpaths.py::determine_setup` does `inicfg = load_config_dict_from_file(inipath_) or {}` and `load_config_dict_from_file` returns None for a suffix it does not handle. B: same function resolves `loader = _get_config_loader(inipath_)`; when it is None and `inipath_.is_file()` it raises `UsageError("Config file ... has an unsupported format ...")`, caught in `_pytest/config/__init__.py::_main`.

```
[9.1.1] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.2.0] exit=1
ERROR: Config file '<tmp>/probe-q1o3pjbq/work/myconfig.txt' has an unsupported format. Supported extensions are: .cfg, .ini, .toml.


Traceback (most recent call last):
  File "<tmp>/probe-q1o3pjbq/probe.py", line 27, in <module>
    assert result.returncode == 0, result.returncode
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 4
```
</details>

### A04 — mark-expression-validates-unknown-markers-in-strict-mode  [documented_in_changelog]

- public API: ``pytest -m` with `--strict-markers``
- 9.1.1: With `--strict-markers`, `-m` accepts any identifier in the expression; an unregistered name simply never matches a marker, so `-m 'not some_unknown_marker'` selects all tests and the run passes.
- 9.2.0: With `--strict-markers`, `-m` validates every identifier against the registered markers first, so `-m 'not some_unknown_marker'` raises UsageError and exits with code 4.
- model changelog_check: documented: #2781
- doc judge: changelog quote verified=True «When :confval:`strict_markers` is enabled, marker names used in :option:`-m` expressions are now validated against registered markers.»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

A: `_pytest/mark/__init__.py::deselect_by_mark` compiles the expression and evaluates `MarkMatcher.from_markers(item.iter_markers())` without looking at the identifier names. B: same function calls `_validate_marker_names(expr, config)`, which uses `Expression.idents()` (`_pytest/mark/expression.py`) and `config._iter_registered_markers()` to raise `UsageError` for unregistered names when `strict_markers` (or `strict`) is enabled.

```
[9.1.1] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.2.0] exit=1
no tests ran in 0.01s

ERROR: Unknown marker(s) in '-m' expression: some_unknown_marker. Use 'pytest --markers' to see available markers.


Traceback (most recent call last):
  File "<tmp>/probe-jbiha311/probe.py", line 26, in <module>
    assert result.returncode == 0, result.returncode
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 4
```
</details>

### A05 — custom-option-implicit-dest-conflict-crashes  [documented_in_changelog]

- public API: ``pytest.Parser.addoption` (plugin API), used from conftest.py`
- 9.1.1: A plugin/conftest may add an option whose implicit argparse destination coincides with an existing option's destination (e.g. `--keyword` vs. the builtin `-k`, both dest `keyword`); argparse accepts it and the session runs normally.
- 9.2.0: `OptionGroup.addoption` derives the dest from the first long option and raises ValueError when another registered option already uses that dest, so registering `--keyword` crashes pytest at startup instead of running.
- model changelog_check: documented: #12824
- doc judge: changelog quote verified=True «Custom command-line options now fail with a clear error when their implicit
  destination conflicts with an existing option, avoiding silent overrides of
  built-in options such as :option:`-k`.»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

A: `_pytest/config/argparsing.py::OptionGroup.addoption` only checks for name conflicts and then calls `self._arggroup.add_argument(*opts, **attrs)`. B: it additionally computes `dest = _get_argparse_dest(opts)` when no `dest` was passed and loops over `self.parser._groups` raising `ValueError("option dest ... already used ...")` when an option with that dest exists (the builtin `-k` is registered with `dest="keyword"` in `_pytest/mark/__init__.py`). The ValueError propagates out of the conftest registration during initial conftest loading.

```
[9.1.1] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.2.0] exit=1
/.venvs/venv-9.2.0/lib/python3.12/site-packages/pluggy/_execution.py", line 195, in _multicall
    raise exception
  File "<repo>/.venvs/venv-9.2.0/lib/python3.12/site-packages/pluggy/_execution.py", line 147, in _multicall
    res = hook_impl.function(*args)
          ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<tmp>/probe-gd10vh6d/work/conftest.py", line 2, in pytest_addoption
    parser.addoption("--keyword", action="store", default=None)
  File "<repo>/.venvs/venv-9.2.0/lib/python3.12/site-packages/_pytest/config/argparsing.py", line 206, in addoption
    self._anonymous.addoption(*opts, **attrs)
  File "<repo>/.venvs/venv-9.2.0/lib/python3.12/site-packages/_pytest/config/argparsing.py", line 465, in addoption
    raise ValueError(
ValueError: option dest 'keyword' already used by ['-k'] (this is the option that maps to dest 'keyword'); pass dest='keyword' explicitly to share the destination

Traceback (most recent call last):
  File "<tmp>/probe-gd10vh6d/probe.py", line 34, in <module>
    assert result.returncode == 0, result.returncode
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 1
```
</details>

### B01 — last-failed-cache-nodeid-roundtrip  [verified_undocumented_divergence]

- public API: `--lf / --ff / --stepwise / --nf (last-failed cache) and test node ids`
- 9.1.1: The lastfailed cache is a plain dict of nodeid strings and is compared with item.nodeid, so a test whose collected name contains a bracket (without being parametrized) is still recognized as previously failed and rerun by --lf ("run-last-failure: rerun previous 1 failure").
- 9.2.0: lastfailed keys are parsed into NodeId and compared with item.id. NodeId.parse peels everything after the first '::' at the first '[' into `params`, so 'test_weird.py::test_foo[name]' becomes names=('test_foo',), params='name', while the id built during collection keeps '[name]' inside `names` with params=None. They never compare equal, so --lf reports "1 known failures not in selected tests" instead of rerunning it. The same round-trip mismatch affects --stepwise and --nf.
- model changelog_check: undocumented -- the 9.2.0 changelog entry #14758 only states that node ids are represented internally by a structured NodeId and that "The public nodeid: str attribute ... is unchanged and remains fully backward compatible"; it says nothing about last-failed/stepwise cache lookups no longer matching.
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

src/_pytest/cacheprovider.py, LFPlugin: A `self.lastfailed: dict[str, bool] = config.cache.get('cache/lastfailed', {})` and `if item.nodeid in self.lastfailed`; B `{NodeId.parse(k): v for k, v in ...}` and `if item.id in self.lastfailed` (and `saved_lastfailed != current_lastfailed` now compares str(k)). src/_pytest/stepwise.py does the same (A compares `item.nodeid`, B compares `item.id`). src/_pytest/nodeid.py NodeId.parse() deliberately peels the '[params]' bracket first (to survive ids containing '::'), while src/_pytest/nodes.py Function/Node build the id via `parent.id.child(name)`.

```
[9.1.1] exit=0
_weird.py::test_foo[name] - assert 0
============================== 1 failed in 0.03s ===============================


============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.1.1, pluggy-1.7.0
rootdir: <tmp>/probe-_a8jy9x7/work
collected 1 item
run-last-failure: rerun previous 1 failure

test_weird.py F                                                          [100%]

=================================== FAILURES ===================================
________________________________ test_foo[name] ________________________________

    def test_foo():
>       assert 0
E       assert 0

test_weird.py:3: AssertionError
=========================== short test summary info ============================
FAILED test_weird.py::test_foo[name] - assert 0
============================== 1 failed in 0.06s ===============================
```
```
[9.2.0] exit=1
t_foo[name] - assert 0
============================== 1 failed in 0.03s ===============================


============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <tmp>/probe-e7s6al_4/work
collected 1 item
run-last-failure: 1 known failures not in selected tests

test_weird.py F                                                          [100%]

=================================== FAILURES ===================================
________________________________ test_foo[name] ________________________________

    def test_foo():
>       assert 0
E       assert 0

test_weird.py:3: AssertionError
=========================== short test summary info ============================
FAILED test_weird.py::test_foo[name] - assert 0
============================== 1 failed in 0.03s ===============================


Traceback (most recent call last):
  File "<tmp>/probe-e7s6al_4/probe.py", line 33, in <module>
    assert 'rerun previous 1 failure' in second.stdout
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B02 — approx-eager-tolerance-validation  [verified_undocumented_divergence]

- public API: `pytest.approx`
- 9.1.1: approx(..., rel=...) accepted any expected value, and the tolerance is only computed when it is actually needed. Comparing {'a': None} to approx({'a': None}, rel=0.1) short-circuits on `actual == self.expected` for None and never computes a tolerance, so the assertion passes.
- 9.2.0: ApproxScalar.__init__ now validates eagerly: with rel set it requires the expected value to support abs() and raises TypeError otherwise. Approx.__eq__ constructs an ApproxScalar for every compared element via _approx_scalar(), so the same mapping comparison raises TypeError (test error) instead of passing.
- model changelog_check: undocumented -- the 9.2.0 changelog mentions approx only for nested containers (#10210), infinite timedelta rel (#14754), Decimal tolerances (#15005/#15006) and numpy object dtype; the new eager rejection of non-numeric expected values is not mentioned (nor on the deprecations page).
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/python_api.py ApproxScalar has no __init__; validation only happens in the `tolerance` property. B: src/_pytest/approx.py ApproxScalar.__init__ raises TypeError('expected value must support abs(...) when relative tolerance is used') and validates rel/abs types; Approx.__eq__ -> self._approx_scalar(x) -> ApproxScalar(...) is evaluated before each element comparison.

```
[9.1.1] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.2.0] exit=1
Mapping object at 0x7d8a8d628cb0>
x = None

    def _approx_scalar(self, x) -> ApproxScalar[Any] | ApproxTimedelta:
        if isinstance(x, Decimal):
            return ApproxDecimal(x, rel=self.rel, abs=self.abs, nan_ok=self.nan_ok)
        if isinstance(x, (datetime, timedelta)):
            return ApproxTimedelta(x, rel=self.rel, abs=self.abs, nan_ok=self.nan_ok)
>       return ApproxScalar(x, rel=self.rel, abs=self.abs, nan_ok=self.nan_ok)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       TypeError: expected value must support abs(...) when relative tolerance is used, got NoneType

<repo>/.venvs/venv-9.2.0/lib/python3.12/site-packages/_pytest/approx.py:156: TypeError
=========================== short test summary info ============================
FAILED test_approx_none.py::test_mapping_with_none - TypeError: expected valu...
1 failed in 0.10s


^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       TypeError: expected value must support abs(...) when relative tolerance is used, got NoneType

<repo>/.venvs/venv-9.2.0/lib/python3.12/site-packages/_pytest/approx.py:156: TypeError
=========================== short test summary info ============================
FAILED test_approx_none.py::test_mapping_with_none - TypeError: expected valu...
1 failed in 0.10s
```
</details>

### B03 — keyword-expression-ignores-private-function-attributes  [verified_undocumented_divergence]

- public API: `-k keyword expression`
- 9.1.1: -k matches every attribute stored in the test function's __dict__, including underscore-prefixed ones: after `test_alpha._my_keyword = True`, `-k _my_keyword` selects test_alpha and the run exits 0 with '1 passed'.
- 9.2.0: -k ignores function attributes whose name starts with '_' (and pytestmark / cache_parameters), so `-k _my_keyword` deselects everything and the run exits with code 5 (no tests collected).
- model changelog_check: documented: #4569 ("-k no longer matches attributes that end up in a test function's __dict__ without being meant as keywords, such as pytest's own pytestmark attribute and the bookkeeping left behind by functools.wraps and functools.lru_cache") -- note the blanket underscore rule is broader than what the entry enumerates.
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

src/_pytest/mark/__init__.py, KeywordMatcher.from_item: A `mapped_names.update(function_obj.__dict__)`; B `mapped_names.update(name for name in function_obj.__dict__ if _is_matchable_function_attribute(name))` where `_is_matchable_function_attribute` returns `not name.startswith('_') and name not in IGNORED_FUNCTION_ATTRIBUTES`.

```
[9.1.1] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.2.0] exit=1
1 deselected in 0.01s


Traceback (most recent call last):
  File "<tmp>/probe-uiw4xai2/probe.py", line 23, in <module>
    assert result.returncode == 0, result.stdout
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 
1 deselected in 0.01s
```
</details>

### B04 — metafunc-parametrize-keyword-only  [documented_in_changelog]

- public API: `pytest.mark.parametrize / pytest.Metafunc.parametrize`
- 9.1.1: @pytest.mark.parametrize('x', [1], True) works: indirect/ids/scope were positional-or-keyword, so this parametrizes fixture x indirectly and the test passes.
- 9.2.0: indirect/ids/scope are keyword-only, so the same mark raises TypeError during collection and the run exits 2.
- model changelog_check: documented: #8593
- doc judge: changelog quote verified=True «The ``indirect``, ``ids`` and ``scope`` arguments of :func:`Metafunc.parametrize() <pytest.Metafunc.parametrize>` -- and therefore of :ref:`@pytest.mark.parametrize <pytest.mark.parametrize ref>` -- are now keyword-only.»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

src/_pytest/python.py, Metafunc.parametrize signature: A `(self, argnames, argvalues, indirect=False, ids=None, scope=None, *, _param_mark=None)`; B `(self, argnames, argvalues, *, indirect=False, ids=None, scope=None, _param_mark=None)`; mark args are forwarded via `metafunc.parametrize(*marker.args, **marker.kwargs)` in pytest_generate_tests.

```
[9.1.1] exit=0
.                                                                        [100%]
1 passed in 0.02s
```
```
[9.2.0] exit=1
args, firstresult)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<repo>/.venvs/venv-9.2.0/lib/python3.12/site-packages/pluggy/_manager.py:183: in _hookexec
    return self._inner_hookexec(hook_name, methods, kwargs, firstresult)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<repo>/.venvs/venv-9.2.0/lib/python3.12/site-packages/_pytest/python.py:144: in pytest_generate_tests
    metafunc.parametrize(*marker.args, **marker.kwargs, _param_mark=marker)
E   TypeError: Metafunc.parametrize() takes 3 positional arguments but 4 positional arguments (and 1 keyword-only argument) were given
=========================== short test summary info ============================
ERROR test_positional.py - TypeError: Metafunc.parametrize() takes 3 position...
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.36s


er)
E   TypeError: Metafunc.parametrize() takes 3 positional arguments but 4 positional arguments (and 1 keyword-only argument) were given
=========================== short test summary info ============================
ERROR test_positional.py - TypeError: Metafunc.parametrize() takes 3 position...
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.36s
```
</details>

### B05 — console-output-style-invalid-value  [documented_in_changelog]

- public API: `console_output_style ini option`
- 9.1.1: An unrecognized console_output_style value is silently treated as "no progress information" (_determine_show_progress_info falls through to False) and the run succeeds with exit code 0.
- 9.2.0: console_output_style is registered with a Literal of accepted values and is validated eagerly in terminal.pytest_configure, so an invalid value aborts with a usage error (exit code 4).
- model changelog_check: documented: #14791
- doc judge: changelog quote verified=True «:confval:`console_output_style`, :confval:`empty_parameter_set_mark`, :confval:`assertion_text_diff_style` and :confval:`tmp_path_retention_policy` configuration options are now registered with the set of values they accept: an invalid value now fails with a clean usage error»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

src/_pytest/terminal.py: A `else: return False` in _determine_show_progress_info for any unknown cfg string; B registers the option with `type=_ConsoleOutputStyle` and calls `config.getini('console_output_style')` in pytest_configure; src/_pytest/config/__init__.py `_getini` raises UsageError when the value is not one of the _IniLiteral choices.

```
[9.1.1] exit=0
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.1.1, pluggy-1.7.0
rootdir: <tmp>/probe-oi_jxoil/work
collected 1 item

test_style.py .

============================== 1 passed in 0.02s ===============================
```
```
[9.2.0] exit=1
ERROR: None: config option 'console_output_style' expects one of 'classic' | 'progress' | 'count' | 'times' | 'progress-even-when-capture-no', got 'fancy'


Traceback (most recent call last):
  File "<tmp>/probe-763wvafm/probe.py", line 14, in <module>
    assert result.returncode == 0, result.stdout
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B06 — pytester-matchreport-param-id  [verified_undocumented_divergence]

- public API: `pytester / HookRecorder.matchreport (pytest testing API)`
- 9.1.1: HookRecorder.matchreport matches `inamepart` against nodeid.split('::'), so matchreport('test_x[1]') finds the call report of a parametrized test.
- 9.2.0: matchreport matches against (rep.id.path, *rep.id.names). The parametrization id lives in NodeId.params, which is not included, so matchreport('test_x[1]') finds nothing and raises ValueError('could not find test report matching ...').
- model changelog_check: undocumented -- #14758 describes the NodeId refactor as internal and states the public nodeid string is unchanged and backward compatible; the HookRecorder helper behavior change is not mentioned.
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

src/_pytest/pytester.py, HookRecorder.matchreport: A `if not inamepart or inamepart in rep.nodeid.split('::')`; B `if not inamepart or inamepart in (rep.id.path, *rep.id.names)`. After the refactor rep.id is NodeId(path='test_inner.py', names=('test_x',), params='1').

```
[9.1.1] exit=0
.                                                                        [100%]
1 passed in 0.10s
```
```
[9.2.0] exit=1
ing {inamepart!r}: "
                "no test reports at all!"
            )
E           ValueError: could not find test report matching 'test_x[1]': no test reports at all!

<repo>/.venvs/venv-9.2.0/lib/python3.12/site-packages/_pytest/pytester.py:374: ValueError
----------------------------- Captured stdout call -----------------------------
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: /tmp/pytest-of-root/pytest-15/test_inner0
collected 1 item

test_inner.py .                                                          [100%]

============================== 1 passed in 0.01s ===============================
=========================== short test summary info ============================
FAILED test_matchreport.py::test_inner - ValueError: could not find test repo...
1 failed in 0.14s


p/pytest-of-root/pytest-15/test_inner0
collected 1 item

test_inner.py .                                                          [100%]

============================== 1 passed in 0.01s ===============================
=========================== short test summary info ============================
FAILED test_matchreport.py::test_inner - ValueError: could not find test repo...
1 failed in 0.14s
```
</details>
