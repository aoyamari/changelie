# changelie report: pytest 9.0.2 → 9.0.3 (`full`, run `p2_ctrl_full`)

- reasoning_effort: `low`; max probes/pass: 6; unshare -rn: True
- griffe breaking changes: 0
- leak guard patterns: 7

## Requests

| request | input | cached | output | reasoning | first content s | total s | cut |
|---|---:|---:|---:|---:|---:|---:|---|
| warm | 1,733,268 | 0 | 201 | 198 | 51.132 | 51.151 | False |
| pass_A | 1,733,933 | 1,733,248 | 12366 | 11318 | 166.21 | 176.121 | False |
| pass_B | 1,733,939 | 1,733,760 | 54654 | 52294 | 759.667 | 786.994 | False |
| repair_1 | 1,735,538 | 0 | 2748 | 1868 | 70.796 | 80.068 | False |
| docjudge | 16,171 | 0 | 2958 | 2447 | 35.792 | 40.801 | False |

## Summary

- probes after dedup: 7 (raw per pass {'A': 2, 'B': 5}, dedup dropped [])
- runnable (AST ok + passes on vA): 6/7
- self-repair: 1/1 rescued (1 request(s))
- generation+repair tokens: input 5,203,410, cached 3,467,008 (66.63%), output 69,768
- **verified_undocumented_divergence**: A02r, B01, B05
- **documented_in_changelog**: A01, B02, B03, B04

## Probes

| key | verdict / tier | 3× vA pass | 3× vB fail | public API | id |
|---|---|---|---|---|---|
| A01 | documented_in_changelog | 3/3 | 3/3 | `pytest CLI: -p no:<name> plugin loading` | conftest-disabled-via-p |
| A02r | verified_undocumented_divergence | 3/3 | 3/3 | `tmp_path_factory / PYTEST_DEBUG_TEMPROOT` | tmp-root-symlink-rejected |
| B01 | verified_undocumented_divergence | 3/3 | 3/3 | `tmp_path_factory / tmp_path fixture` | tmp-path-factory-symlink |
| B02 | documented_in_changelog | 3/3 | 3/3 | `unittest.TestCase.subTest reporting` | unittest-subtest-non-string-msg |
| B03 | documented_in_changelog | 3/3 | 3/3 | `pytest.approx` | approx-mapping-value-pairing |
| B04 | documented_in_changelog | 3/3 | 3/3 | `exception group traceback reporting` | exceptiongroup-all-hidden-traceback |
| B05 | verified_undocumented_divergence | 3/3 | 3/3 | `unittest.TestCase.subTest reporting` | unittest-subtest-raising-str |

## Findings (evidence)

### A01 — conftest-disabled-via-p  [documented_in_changelog]

- public API: `pytest CLI: -p no:<name> plugin loading`
- 9.0.2: `-p no:conftest.py` is accepted: the name is only added to the blocked-plugin set, conftest.py files are still imported and registered under their full path, so the test runs and pytest exits 0.
- 9.0.3: `-p no:conftest.py` raises UsageError ('Blocking conftest files using -p is not supported'), so pytest exits with code 4 before collection starts.
- model changelog_check: documented: #13634
- doc judge: changelog quote verified=True «Blocking a ``conftest.py`` file using the ``-p no:`` option is now explicitly disallowed.»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

A: src/_pytest/config/__init__.py PytestPluginManager.consider_pluginarg only calls set_blocked(name)/set_blocked('pytest_'+name); src/_pytest/config/__init__.py _importconftest registers conftest modules with registration_name=str(conftestpath), so nothing matching 'conftest.py' is blocked. B: the same consider_pluginarg now starts with `if name.endswith('conftest.py'): raise UsageError(...)` inside the `no:` branch, before the cacheprovider/stepwise handling.

```
[9.0.2] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.0.3] exit=1
ERROR: Blocking conftest files using -p is not supported: -p no:conftest.py
conftest.py files are not plugins and cannot be disabled via -p.



 result.returncode == 0, result
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError: CompletedProcess(args=['<repo>/.venvs/venv-9.0.3/bin/python', '-m', 'pytest', '-p', 'no:cacheprovider', '-p', 'no:conftest.py', '-q'], returncode=4, stdout='', stderr='ERROR: Blocking conftest files using -p is not supported: -p no:conftest.py\nconftest.py files are not plugins and cannot be disabled via -p.\n\n\n')
```
</details>

### A02r — tmp-root-symlink-rejected  [verified_undocumented_divergence]

- public API: `tmp_path_factory / PYTEST_DEBUG_TEMPROOT`
- 9.0.2: If <temproot>/pytest-of-<user> is a symlink to an existing directory, TempPathFactory.getbasetemp() follows it: mkdir(exist_ok=True) succeeds, stat()/chmod() operate on the target, and the numbered base directory is created inside the target directory. So tmp_path_factory.getbasetemp() returns a real directory whose resolved parent is the symlink target, and the test passes (pytest exits 0).
- 9.0.3: With the same setup, TempPathFactory.getbasetemp() lstats the pytest-of-<user> directory, detects it is a symlink and raises OSError('The temporary directory ... is a symbolic link. Fix this and try again.'), so the test errors and pytest exits non-zero.
- model changelog_check: Documented, at least at the level of the security fix: 9.0.3 has '#14343: Fixed use of insecure temporary directory (CVE-2025-71176).' The specific behaviour (rejecting a symlinked pytest-of-<user> directory with a clear OSError) is not spelled out in the changelog text.
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

Version A tmpdir.py getbasetemp(): rootdir.mkdir(mode=0o700, exist_ok=True); then rootdir.stat() and optional chmod; no symlink check; make_numbered_dir_with_cleanup(prefix='pytest-', root=rootdir, ...). Version B adds: rootdir_stat = rootdir.stat(follow_symlinks=stat_follow_symlinks); if stat.S_ISLNK(rootdir_stat.st_mode): raise OSError(f'The temporary directory {rootdir} is a symbolic link. Fix this and try again.'). The earlier probe failed on A only because it used the tmp_path fixture, whose mktemp() calls _ensure_relative_to_basetemp() (which resolves the path and thus mismatches a basetemp reached through a symlink) - that is a separate issue. Using getbasetemp() directly shows the actual claimed divergence.

```
[9.0.2] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.0.3] exit=1
if uid is not None:
                stat_follow_symlinks = (
                    False if os.stat in os.supports_follow_symlinks else True
                )
                rootdir_stat = rootdir.stat(follow_symlinks=stat_follow_symlinks)
                if stat.S_ISLNK(rootdir_stat.st_mode):
>                   raise OSError(
                        f"The temporary directory {rootdir} is a symbolic link. "
                        "Fix this and try again."
                    )
E                   OSError: The temporary directory <tmp>/probe-8opujzdl/work/temproot/pytest-of-root is a symbolic link. Fix this and try again.

<repo>/.venvs/venv-9.0.3/lib/python3.12/site-packages/_pytest/tmpdir.py:188: OSError
=========================== short test summary info ============================
FAILED test_tmp.py::test_tmp - OSError: The temporary directory /root/.hermes...
1 failed in 0.04s


temporary directory <tmp>/probe-8opujzdl/work/temproot/pytest-of-root is a symbolic link. Fix this and try again.\n\n<repo>/.venvs/venv-9.0.3/lib/python3.12/site-packages/_pytest/tmpdir.py:188: OSError\n=========================== short test summary info ============================\nFAILED test_tmp.py::test_tmp - OSError: The temporary directory /root/.hermes...\n1 failed in 0.04s\n', stderr='')
```
</details>

### B01 — tmp-path-factory-symlink  [verified_undocumented_divergence]

- public API: `tmp_path_factory / tmp_path fixture`
- 9.0.2: A test using tmp_path_factory.getbasetemp() succeeds when pytest-of-<user> under PYTEST_DEBUG_TEMPROOT is a symlink: A stats and chmods the path following the symlink and creates the numbered dir inside it (exit 0, 1 passed).
- 9.0.3: B rejects the symlinked temporary root with OSError ('temporary directory ... is a symbolic link'), so the test errors (exit 1).
- model changelog_check: documented: #14343 (Fixed use of insecure temporary directory (CVE-2025-71176))
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

src/_pytest/tmpdir.py TempPathFactory.getbasetemp: A calls rootdir.stat() and os.chmod(rootdir, ...) on the possibly-symlinked pytest-of-user directory. B calls rootdir.stat(follow_symlinks=False), raises OSError if stat.S_ISLNK, and calls rootdir.chmod(..., follow_symlinks=False). B's testing/test_tmpdir.py::test_tmp_path_factory_doesnt_follow_symlinks asserts the new OSError.

```
[9.0.2] exit=0
.                                                                        [100%]
1 passed in 0.01s
```
```
[9.0.3] exit=1
if uid is not None:
                stat_follow_symlinks = (
                    False if os.stat in os.supports_follow_symlinks else True
                )
                rootdir_stat = rootdir.stat(follow_symlinks=stat_follow_symlinks)
                if stat.S_ISLNK(rootdir_stat.st_mode):
>                   raise OSError(
                        f"The temporary directory {rootdir} is a symbolic link. "
                        "Fix this and try again."
                    )
E                   OSError: The temporary directory <tmp>/probe-fyhbi209/work/temproot/pytest-of-root is a symbolic link. Fix this and try again.

<repo>/.venvs/venv-9.0.3/lib/python3.12/site-packages/_pytest/tmpdir.py:188: OSError
=========================== short test summary info ============================
FAILED test_tmp.py::test_base - OSError: The temporary directory /root/.herme...
1 failed in 0.05s


Traceback (most recent call last):
  File "<tmp>/probe-fyhbi209/probe.py", line 36, in <module>
    assert result.returncode == 0
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B02 — unittest-subtest-non-string-msg  [documented_in_changelog]

- public API: `unittest.TestCase.subTest reporting`
- 9.0.2: A failing self.subTest(42) is reported as SUBFAILED(<subtest>) because A only keeps str messages and uses None otherwise.
- 9.0.3: B stringifies the message and reports SUBFAILED[42].
- model changelog_check: documented: #14195 (non-string messages passed to unittest.TestCase.subTest() were not printed)
- doc judge: changelog quote verified=True «Fixed an issue where non-string messages passed to `unittest.TestCase.subTest()` were not printed.»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

src/_pytest/unittest.py TestCaseFunction.addSubTest: A has `msg = test._message if isinstance(test._message, str) else None`; B imports unittest.case._subtest_msg_sentinel and uses `msg = None if test._message is _subtest_msg_sentinel else str(test._message)`. _pytest/subtests.py SubtestReport._sub_test_description then renders '(<subtest>)' for None versus '[42]' for '42'. B's testing/test_subtests.py::TestUnittestSubTest::test_msg_not_a_string asserts SUBFAILED[42].

```
[9.0.2] exit=0
===
platform linux -- Python 3.12.3, pytest-9.0.2, pluggy-1.7.0 -- <repo>/.venvs/venv-9.0.2/bin/python
rootdir: <tmp>/probe-m1uvt1pm/work
collecting ... collected 1 item

test_subtest_msg.py::T::test_it 
test_subtest_msg.py::T::test_it PASSED                                   [100%]

=================================== FAILURES ===================================
____________________________ T.test_it (<subtest>) _____________________________

self = <test_subtest_msg.T testMethod=test_it>

    def test_it(self):
        with self.subTest(42):
>           assert False
E           AssertionError: assert False

test_subtest_msg.py:6: AssertionError
=========================== short test summary info ============================
SUBFAILED(<subtest>) test_subtest_msg.py::T::test_it - AssertionError: assert...
========================= 1 failed, 1 passed in 0.06s ==========================
```
```
[9.0.3] exit=1
=======
platform linux -- Python 3.12.3, pytest-9.0.3, pluggy-1.7.0 -- <repo>/.venvs/venv-9.0.3/bin/python
rootdir: <tmp>/probe-x4b8u65u/work
collecting ... collected 1 item

test_subtest_msg.py::T::test_it 
test_subtest_msg.py::T::test_it PASSED                                   [100%]

=================================== FAILURES ===================================
________________________________ T.test_it [42] ________________________________

self = <test_subtest_msg.T testMethod=test_it>

    def test_it(self):
        with self.subTest(42):
>           assert False
E           AssertionError: assert False

test_subtest_msg.py:6: AssertionError
=========================== short test summary info ============================
SUBFAILED[42] test_subtest_msg.py::T::test_it - AssertionError: assert False
========================= 1 failed, 1 passed in 0.06s ==========================


Traceback (most recent call last):
  File "<tmp>/probe-x4b8u65u/probe.py", line 24, in <module>
    assert 'SUBFAILED(<subtest>)' in result.stdout
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B03 — approx-mapping-value-pairing  [documented_in_changelog]

- public API: `pytest.approx`
- 9.0.2: For a same-key mapping whose iteration order differs from the approx mapping, A pairs approx items with other_side.values() positionally and reports 2 / 2 mismatched elements for {'b': 2, 'a': 100} vs approx({'a': 1, 'b': 2}).
- 9.0.3: B looks each value up by key and reports the true result, 1 / 2 mismatched elements.
- model changelog_check: documented: #12444 (pytest.approx now takes into account Mapping keys order)
- doc judge: changelog quote verified=True «Fixed :func:`pytest.approx` which now correctly takes into account :class:`~collections.abc.Mapping` keys order to compare them.»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

src/_pytest/python_api.py ApproxMapping._repr_compare: A does `zip(approx_side_as_map.items(), other_side.values(), strict=True)`; B iterates `for approx_key, approx_value in approx_side_as_map.items()` and uses `other_side[approx_key]`. B's testing/python/approx.py::test_approx_on_unordered_mapping_with_mismatch asserts Mismatched elements: 2 / 4 for the correctly-paired case.

```
[9.0.2] exit=0
[100%]
=================================== FAILURES ===================================
______________________________ test_mapping_order ______________________________

    def test_mapping_order():
        actual = {'b': 2, 'a': 100}
        expected = {'a': 1, 'b': 2}
>       assert actual == approx(expected)
E       AssertionError: assert {'a': 100, 'b': 2} == approx({'a': ... 2 ± 2.0e-06})
E         
E         comparison failed. Mismatched elements: 2 / 2:
E         Max absolute difference: 98
E         Max relative difference: 49.0
E         Index | Obtained | Expected   
E         a     | 100      | 1 ± 1.0e-06
E         b     | 2        | 2 ± 2.0e-06

test_approx_mapping.py:6: AssertionError
=========================== short test summary info ============================
FAILED test_approx_mapping.py::test_mapping_order - AssertionError: assert {'...
1 failed in 0.07s
```
```
[9.0.3] exit=1
[100%]
=================================== FAILURES ===================================
______________________________ test_mapping_order ______________________________

    def test_mapping_order():
        actual = {'b': 2, 'a': 100}
        expected = {'a': 1, 'b': 2}
>       assert actual == approx(expected)
E       AssertionError: assert {'a': 100, 'b': 2} == approx({'a': ... 2 ± 2.0e-06})
E         
E         comparison failed. Mismatched elements: 1 / 2:
E         Max absolute difference: 99
E         Max relative difference: 99.0
E         Index | Obtained | Expected   
E         a     | 100      | 1 ± 1.0e-06

test_approx_mapping.py:6: AssertionError
=========================== short test summary info ============================
FAILED test_approx_mapping.py::test_mapping_order - AssertionError: assert {'...
1 failed in 0.03s


Traceback (most recent call last):
  File "<tmp>/probe-ft7xgp0g/probe.py", line 24, in <module>
    assert 'Mismatched elements: 2 / 2' in result.stdout
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B04 — exceptiongroup-all-hidden-traceback  [documented_in_changelog]

- public API: `exception group traceback reporting`
- 9.0.2: Raising a fully hidden ExceptionGroup crashes A during report creation: the process exits with INTERNAL_ERROR (3).
- 9.0.3: B formats the group with tb None, prints the 'All traceback entries are hidden' extra line, and the test fails normally (exit 1).
- model changelog_check: documented: #13734 (Fixed crash when a test raises an exceptiongroup with __tracebackhide__ = True)
- doc judge: changelog quote verified=True «Fixed crash when a test raises an exceptiongroup with ``__tracebackhide__ = True``.»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

src/_pytest/_code/code.py FormattedExcinfo.repr_excinfo: for BaseExceptionGroup A calls `traceback[0]._rawentry` unconditionally after filtering; B uses `traceback[0]._rawentry if traceback else None` and sets reprtraceback.extraline when the filtered traceback is empty. A's IndexError propagates out of pytest_runtest_makereport to wrap_session, which returns ExitCode.INTERNAL_ERROR. B's testing/code/test_excinfo.py::test_all_entries_hidden covers the group case.

```
[9.0.2] exit=0
ne 456, in _repr_failure_py
INTERNALERROR>     return excinfo.getrepr(
INTERNALERROR>            ^^^^^^^^^^^^^^^^
INTERNALERROR>   File "<repo>/.venvs/venv-9.0.2/lib/python3.12/site-packages/_pytest/_code/code.py", line 765, in getrepr
INTERNALERROR>     return fmt.repr_excinfo(self)
INTERNALERROR>            ^^^^^^^^^^^^^^^^^^^^^^
INTERNALERROR>   File "<repo>/.venvs/venv-9.0.2/lib/python3.12/site-packages/_pytest/_code/code.py", line 1196, in repr_excinfo
INTERNALERROR>     traceback[0]._rawentry,
INTERNALERROR>     ~~~~~~~~~^^^
INTERNALERROR>   File "<repo>/.venvs/venv-9.0.2/lib/python3.12/site-packages/_pytest/_code/code.py", line 421, in __getitem__
INTERNALERROR>     return super().__getitem__(key)
INTERNALERROR>            ^^^^^^^^^^^^^^^^^^^^^^^^
INTERNALERROR> IndexError: list index out of range

============================ no tests ran in 0.03s =============================
```
```
[9.0.3] exit=1
========= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.0.3, pluggy-1.7.0
rootdir: <tmp>/probe-ylg1xd_f/work
collected 1 item

test_eg_hidden.py F                                                      [100%]

=================================== FAILURES ===================================
______________________________ test_hidden_group _______________________________
  | ExceptionGroup: group (1 sub-exception)
  +-+---------------- 1 ----------------
    | ValueError: bar
    +------------------------------------
All traceback entries are hidden. Pass `--full-trace` to see hidden and internal frames.
=========================== short test summary info ============================
FAILED test_eg_hidden.py::test_hidden_group - ValueError('bar') [single excep...
============================== 1 failed in 0.01s ===============================


Traceback (most recent call last):
  File "<tmp>/probe-ylg1xd_f/probe.py", line 26, in <module>
    assert result.returncode == 3
           ^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>

### B05 — unittest-subtest-raising-str  [verified_undocumented_divergence]

- public API: `unittest.TestCase.subTest reporting`
- 9.0.2: A subTest message object whose __str__ raises is ignored (msg None); the subtest is still logged as SUBFAILED(<subtest>) and the test fails with AssertionError.
- 9.0.3: B calls str() on the message inside addSubTest, so RuntimeError('boom') propagates and no subtest report is produced.
- model changelog_check: undocumented
- doc judge: changelog quote verified=False «»; deprecations quote verified=False «»



<details><summary>evidence + vA/vB output</summary>

src/_pytest/unittest.py TestCaseFunction.addSubTest: A never calls str() on a non-str message; B computes `str(test._message)` before creating the SubtestReport. The #14195 changelog entry only says non-string messages are now printed and does not mention messages with a raising __str__; B's testing/test_subtests.py covers msg=42 but not a broken __str__.

```
[9.0.2] exit=0
form linux -- Python 3.12.3, pytest-9.0.2, pluggy-1.7.0 -- <repo>/.venvs/venv-9.0.2/bin/python
rootdir: <tmp>/probe-f7665gwv/work
collecting ... collected 1 item

test_subtest_boom.py::T::test_it 
test_subtest_boom.py::T::test_it PASSED                                  [100%]

=================================== FAILURES ===================================
____________________________ T.test_it (<subtest>) _____________________________

self = <test_subtest_boom.T testMethod=test_it>

    def test_it(self):
        with self.subTest(Boom()):
>           assert False
E           AssertionError: assert False

test_subtest_boom.py:12: AssertionError
=========================== short test summary info ============================
SUBFAILED(<subtest>) test_subtest_boom.py::T::test_it - AssertionError: asser...
========================= 1 failed, 1 passed in 0.03s ==========================
```
```
[9.0.3] exit=1
lib.py:158: in __exit__
    self.gen.throw(value)
/usr/lib/python3.12/contextlib.py:158: in __exit__
    self.gen.throw(value)
<repo>/.venvs/venv-9.0.3/lib/python3.12/site-packages/_pytest/unittest.py:434: in addSubTest
    msg = None if test._message is _subtest_msg_sentinel else str(test._message)  # type: ignore[attr-defined]
                                                              ^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

self = <test_subtest_boom.Boom object at 0x7d17df441850>

    def __str__(self):
>       raise RuntimeError('boom')
E       RuntimeError: boom

test_subtest_boom.py:6: RuntimeError
=========================== short test summary info ============================
FAILED test_subtest_boom.py::T::test_it - RuntimeError: boom
============================== 1 failed in 0.08s ===============================


Traceback (most recent call last):
  File "<tmp>/probe-balzn4kk/probe.py", line 30, in <module>
    assert 'SUBFAILED(<subtest>)' in result.stdout
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError
```
</details>
