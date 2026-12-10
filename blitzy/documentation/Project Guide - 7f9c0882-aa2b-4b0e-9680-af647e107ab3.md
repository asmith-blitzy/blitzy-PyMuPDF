# 1. Executive Summary

## 1.1 Project Overview

This project removes OS command injection (CWE-78, Medium) from PyMuPDF's in-tree PEP 517 build backend. `setup.py` composed build commands as strings and ran them through `/bin/sh` or `cmd.exe`, so shell syntax in checkout paths, MuPDF locations, environment overrides or tool output could execute during `pip`, CI and packager builds. Every launch `setup.py` authors — the five cited `shell=True` calls and 13 calls through `pipcl.run` — now passes an argv list with `shell=False`. `pipcl.run` gains a list/tuple form with `cwd=`, and `tests/test_setup_subprocess.py` guards against regression. It serves maintainers, CI owners and packagers who build PyMuPDF from source.

## 1.2 Completion Status

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'pie1': '#5B39F3', 'pie2': '#FFFFFF', 'pieStrokeColor': '#B23AF2', 'pieOuterStrokeColor': '#B23AF2'}}}%%
pie title Project Completion — 80.8% Complete
    "Completed Work (63h)" : 63
    "Remaining Work (15h)" : 15
```

| Metric | Hours |
|---|---|
| Total Hours | 78 |
| Completed Hours (Baseline: Human with agentic-assist) | 63 |
| Remaining Hours | 15 |

**Calculation:** 63 completed hours ÷ 78 total hours = **80.8% complete**. All code deliverables are complete; the remaining hours are the AAP's platform release clearance and owner sign-off.

## 1.3 Key Accomplishments

- [x] All 18 setup-authored launches run as argv with `shell=False`: 8 direct `subprocess.run` calls and 12 `pipcl.run` list calls; bandit B602 findings fall from 5 to 0
- [x] `pipcl.run` accepts a list/tuple argv and `cwd=`, delivering `shell=False` to both `subprocess.run` and `subprocess.Popen`; string callers are unchanged
- [x] `git_info()` returns the pre-fix results in all six repository states (clean, dirty, failing diff, unborn HEAD, no repository, no git)
- [x] The native-Windows SWIG version probe launches only an existing `.exe` (`_swig_program`), documented under `PYMUPDF_SETUP_SWIG`
- [x] The AST guard flags all 18 original sites (23 findings) in the pre-fix `setup.py` and none in the fixed file
- [x] Cold Linux build on Python 3.14: wheel metadata matches git and SWIG, and the full suite passes 392 of 392
- [x] Python 3.10 floor compiles; no dependency or import added; changes confined to the three planned files

## 1.4 Critical Unresolved Issues

Four items remain open, all release clearance or owner decisions. Code work is open on 0 of the 5 cited calls (0 of 18 converted launches).

| Issue | Impact | Owner | ETA |
|---|---|---|---|
| Native Windows build and test not yet run (AAP 0.10.3 release gate) | Windows release is held; `git`/`swig.exe` lookup, `list2cmdline` quoting and the `git:` checkout-ID probe are unverified on Windows | Maintainer / CI | 6h |
| macOS and Pyodide hosted workflows not run | Homebrew and Pyodide paths are verified only by boundary checks | Maintainer / CI | 3h |
| Cygwin, MSYS2, OpenBSD/FreeBSD and GraalPy have no workflow | Release on these platforms needs maintainer acceptance, including the Cygwin wrapper environment (Section 5.2) | Maintainer | 2h |
| Native Windows build logs now print the uncommitted `git diff` | Local patch contents can appear in Windows CI logs, as they already do on POSIX | Maintainer / security owner | 1h |

## 1.5 Access Issues

| System/Resource | Type of Access | Issue Description | Resolution Status | Owner |
|---|---|---|---|---|
| Native Windows and macOS hosts (`windows-2022`, macOS runners) | Build and test execution | Validation ran on Linux only; no Windows or macOS host was available | Open | Maintainer |
| GitHub Actions for this branch | CI dispatch | No CI run is recorded for the branch; `test_multiple.yml` and `test_pyodide.yml` must be dispatched by someone with workflow permission | Open | Maintainer |

## 1.6 Recommended Next Steps

1. [High] Dispatch `test_multiple.yml` on `windows-2022` (default and `git:` MuPDF); confirm the SWIG probe, `mupdf git id:` line and wheel metadata.
2. [Medium] Run the macOS jobs of `test_multiple.yml` and `test_pyodide.yml`.
3. [Medium] Sign off the divergences in Section 5.2.
4. [Medium] Record maintainer acceptance for Cygwin, MSYS2, OpenBSD/FreeBSD and GraalPy.
5. [Low] Decide how Windows build logs treat the uncommitted diff.

# 2. Project Hours Breakdown

## 2.1 Completed Work Detail

| Component | Hours | Description |
|---|---|---|
| Five cited launches (AAP 0.5.1) | 10 | `_git_get_branch`, the three `git_info` launches (`git show --no-patch`, `git diff`, `git rev-parse`), the Windows MuPDF wrapper and the Unix wrapper plus `ls -l` listing, rewritten as argv with `cwd=`/`env=` and literal `shell=False` (`setup.py` L381–525, L985–1021, L1178–1223) |
| Thirteen helper launches (AAP 0.5.2) | 6 | `git_patch` (5 calls), the `git:` checkout-ID probe as a direct launch, the SWIG probe, Homebrew `brew`/`ls` probes, `cc`/`c++` probes with OpenBSD/FreeBSD `CXX` word splitting, and the GraalPy listing (`setup.py` L547–557, L605–622, L876, L1090–1111, L1184) |
| SWIG probe executable policy (AAP 0.4.1) | 4 | `_swig_program()` dequoting and native-Windows `.exe`-only `PATH` search, with the rewritten `PYMUPDF_SETUP_SWIG` docstring (`setup.py` L183–210, L340–378) |
| `pipcl.run` list/tuple argv form (AAP 0.5.2) | 8 | Type dispatch, snapshot validation with `TypeError`/`ValueError`, `cwd=` in both forms, `shell=`/`cwd=` delivered to `subprocess.run` and `subprocess.Popen`, argv `Running:` display and docstring (`pipcl.py` `run()`) |
| Log display helpers | 3 | `_command_text()` (`shlex.join` / `list2cmdline`), `_display_text()` and the matching escape in `run()` so undecodable names never abort a launch; directory display via `os.fsdecode` |
| Regression module (AAP 0.8.2) | 14 | `tests/test_setup_subprocess.py`: scope-aware AST guard over `setup.py` and the real-child `pipcl.run` argv test with a launch observer and strict-stream cases |
| AAP 0.10.1 acceptance checks | 5 | Lexical assertions and 18-file census, bandit B602/B604/B605, the parity, git and boundary verification script, Python 3.10 compile |
| Cross-platform boundary and injection verification | 6 | Windows, Cygwin, BSD and Homebrew branches driven on Linux with platform checks stubbed; inert shell-syntax payloads at every launch |
| Build gate | 3 | Cold wheel build, installed-metadata oracle, full 392-test suite and library/CLI smoke test on Python 3.14 |
| Code review and documentation accuracy | 4 | Review of all three files against the AAP; docstrings and comments matched to delivered behaviour |
| **Total** | **63** | |

## 2.2 Remaining Work Detail

| Category | Hours | Priority |
|---|---|---|
| Native Windows build and test gate (`test_multiple.yml` `windows-2022`, default and `git:` MuPDF), with triage of any failure | 6 | High |
| macOS and Pyodide hosted workflow runs | 3 | Medium |
| Maintainer acceptance or native runs for Cygwin, MSYS2, OpenBSD/FreeBSD and GraalPy | 2 | Medium |
| Maintainer review and sign-off of the change and its divergences (Section 5.2) | 3 | Medium |
| Decision on the uncommitted diff printed in native Windows build logs | 1 | Low |
| **Total** | **15** | |

The Windows estimate carries medium confidence: a clean run takes about 2 hours, while a platform failure could need 4–10 hours of diagnosis.

## 2.3 Hours Summary

Completed 63h + Remaining 15h = **78h total**. Completion = 63 ÷ 78 = **80.8%**.

# 3. Test Results

All results below were executed on the final tree (commit `adfb360d`) on Linux x86_64 with Python 3.14.4 and SWIG 4.3.1. No coverage tool is configured in the repository (`pytest.ini`, `pyproject.toml`), so coverage is not measured.

| Area / Category | Framework | Tests | Passed | Failed | Coverage | What This Proves |
|---|---|---|---|---|---|---|
| Regression module `tests/test_setup_subprocess.py` (`--noconftest`) | pytest 9.2.0 | 2 | 2 | 0 | Not configured | `setup.py` contains no shell launch the guard recognises, and `pipcl.run` lists reach real children literally in both output modes |
| Full repository suite on the installed wheel, conftest active | pytest 9.2.0 | 392 | 392 | 0 | Not configured | The fix breaks no library, CLI, flake8, codespell, pylint, release or `pipcl`-importing test |
| Setup-only lexical assertions and tracked-file census (`lexical.sh`) | bash + grep | 5 checks | 5 | 0 | — | Exactly 8 `shell=` keywords remain, all `False`; no string commands or `os.system`; the shell-candidate census is the expected 18 files |
| Static scanner on `setup.py` | bandit 1.9.4 (B602, B604, B605) | 1 scan | 1 (0 findings) | 0 | — | No direct shell-enabled subprocess call remains (5 B602 before the fix) |
| `git_info()` parity against the pre-fix revision, real git | Python verification script | 12 child runs (6 states × 2 revisions) | 12 | 0 | — | Clean, dirty, failing-diff, unborn, no-repo and no-git results are unchanged |
| Real-git and launch-boundary checks | Python verification script | 2 check groups | 2 | 0 | — | `git_patch`, the `git:` checkout-ID probe, both MuPDF wrappers, BSD/Homebrew probes, the SWIG policy and `pipcl.run` deliver exact argv, `cwd`, environment, order, failure propagation and display |
| Cold build and installed-metadata oracle (`build_check.sh`) | pip wheel + Python | 1 build, 4 metadata fields | 4 | 0 | — | The converted launches build a real wheel whose `_build.py` sha, diff, branch and SWIG version match the tree |
| Python 3.10 floor | `py_compile` | 3 files | 3 | 0 | — | `setup.py`, `pipcl.py` and the test parse on the declared minimum interpreter |

**Not Covered** — delivered but not exercised by any test or run on its real platform:

- **Native Windows execution:** CreateProcess lookup of `git` and `swig.exe`, `list2cmdline` quoting of real launches, the SWIG probe and `git:` checkout-ID probe inside a Windows build, and `SYSTEMROOT` inheritance in `test_pipcl_run_argv`. Test with the `windows-2022` jobs of `test_multiple.yml`.
- **Cygwin wrapper environment, MSYS2, OpenBSD/FreeBSD `CXX` splitting, GraalPy listing (`setup.py` L1184) and the macOS Homebrew probes:** exercised only with platform checks stubbed on Linux.
- **Pyodide:** the early return in `test_pipcl_run_argv` has not run on a Pyodide host.
- **`git:` MuPDF builds end to end:** the checkout-ID probe ran against a local clone and failure stubs, not inside a full `PYMUPDF_SETUP_MUPDF_BUILD=git:…` wheel build.
- **`setup.py` `_display_text()` under a strict stdout encoding:** no committed test drives the wrapper or branch-probe displays with an undecodable directory name; only the `pipcl.run` copy has strict-stream coverage.
- **`_git_get_branch()` and `git_patch()`:** neither has a caller in the build; only the verification script calls them.
- **The guard itself:** no committed test proves `_setup_findings` still detects a seeded regression, so an edit that made it vacuous would pass CI.

# 4. Runtime Validation & UI Verification

PyMuPDF's build backend has no UI, server or authentication; runtime validation drove the build, the installed wheel and the `pipcl.run` helper.

- ✅ **Cold wheel build (Linux, Python 3.14.4)** — MuPDF compiled through the argv wrapper; the `cc`/`c++` probes, wrapper chain, build-directory label, `ls -l` listing, `Finished building mupdf.` and `swig -version` probe logged in order (`setup.py` L1103–1221, L876); 5 min 45 s including the suite. A rebuild in the same checkout takes 7 s.
- ✅ **Installed wheel** — `import pymupdf` reports `1.26.7 1.26.12`; `pymupdf --help` lists its subcommands.
- ✅ **Build metadata** — `pymupdf/_build.py` sha, diff and branch equal `git rev-parse HEAD`, `git diff` and the branch name; `swig_version` is `4.3.1`.
- ✅ **`pipcl.run` argv form** — `pipcl.run(['echo', 'a;b', '$HOME'], cwd='tests')` logs `Running: cd tests && echo 'a;b' '$HOME'` and prints `a;b $HOME` literally; the string form still runs `echo one && echo two` through the shell; `[]` raises `ValueError` and a non-`str` item raises `TypeError` before anything is logged or launched.
- ⚠ **Native Windows** (wrapper, SWIG `.exe` selection, `git` lookup, `git:` probe) — exercised only by Linux recorders with `pipcl.windows()` stubbed; never run on Windows.
- ⚠ **Cygwin, MSYS2, OpenBSD/FreeBSD, GraalPy, macOS Homebrew** — boundary recorder only; never run natively.
- ⚠ **`git:` MuPDF source** — checkout-ID probe exercised with a real local clone, a failing stub `git`, a missing directory and a missing `git`; no full git-sourced wheel build.
- ❌ None failing.

# 5. Compliance & Quality Review

## 5.1 Compliance Matrix

| # | AAP Deliverable | Benchmark | Status | Evidence |
|---|---|---|---|---|
| 1 | SR-1 / SR-4: 18 setup-authored launches use argv and `shell=False` | Security acceptance (0.1.1, 0.12.1) | ✅ PASS | 8 direct `shell=False` calls, 12 `pipcl.run` lists; lexical, AST guard and bandit clean |
| 2 | SR-2: no interpolated value parsed by a shell | Security (0.5.4) | ✅ PASS | Boundary recorder with `;`, `$c`, `#if 1`, spaced paths |
| 3 | SR-3: same program, arguments, `cwd` and environment additions | Backward compatibility (0.8.3) | ✅ PASS (Linux) | Parity OK across 6 git states; METADATA OK |
| 4 | `pipcl.run` list/tuple form with `cwd=` | API contract (0.5.2) | ✅ PASS | `test_pipcl_run_argv`; boundary check |
| 5 | String callers of `pipcl.run` unchanged | Backward compatibility (0.5.2) | ✅ PASS | String-form assertion; 392-test suite including `git_items` callers |
| 6 | Native-Windows SWIG `.exe` policy and docstring | Configuration (0.4.1) | ⚠ PASS on stubs | Boundary SWIG cases; real Windows filesystem not exercised |
| 7 | Regression module | Test coverage (0.8.2) | ✅ PASS | 2 of 2; guard flags 23 findings on the pre-fix file |
| 8 | Python 3.10–3.14 support | Compatibility (0.4.1) | ✅ PASS | `py_compile` on 3.10; build and suite on 3.14 |
| 9 | No dependency or import added | Dependency hygiene (0.5.5, 0.7) | ✅ PASS | Imports unchanged; test imports `ast`, `os`, `sys` only |
| 10 | Changes confined to three files and mapped regions | Minimal change (0.6.2, 0.9, 0.12.2) | ✅ PASS | `git diff e68755ff` hunks |
| 11 | Linux local acceptance | Release clearance (0.10.3) | ✅ PASS | Cold build, METADATA OK, 392 passed |
| 12 | Native Windows and other-platform clearance | Release clearance (0.10.3) | ❌ NOT RUN | No Windows, macOS or BSD run |

## 5.2 AAP & Rule Divergences and Gaps

The AAP records no user-specified rules (AAP 0.11), so every item below is measured against the AAP.

| What the AAP/Rule Required | What Was Delivered Instead | Why It Diverged | Impact | Remediation |
|---|---|---|---|---|
| 0.5.1.4: Windows wrapper launch `subprocess.run(argv, cwd=mupdf_local, shell=False, check=True)`, with no `env=` | On Cygwin the wrapper receives `dict(os.environ)` with `PWD` set to `mupdf_local` when inherited; native Windows keeps `env=None` (`setup.py` L1006–1018) | On Cygwin the legacy `/bin/sh` `cd` updated `PWD` before the wrapper ran; without the shell the child would see a stale `PWD`. SR-3 (same environment) and 0.8.3 (wrapper `PWD`) outrank the per-call spec | Cygwin only; preserves parity; never run on Cygwin | Accept, or confirm on a Cygwin host |
| 0.5.2: list/tuple display "goes through the existing `Running:` logging" | List/tuple commands log only `Running: [cd <dir> && ]<argv>`; the `env_extra` `with:` block is printed for string commands only (`pipcl.py` `run()`, `if shell and env_extra`) | The block prints every extra variable and value at default verbosity, which would put environment data in build logs; 0.5.2 defines the list display as argv plus the `cd` prefix | Less log detail for list calls with `env_extra`; no `setup.py` list call passes it | Confirm at review |
| 0.5.2: a list/tuple of `str` becomes argv; anything else raises `TypeError` | An empty list/tuple raises `ValueError('command list/tuple must not be empty.')` before logging or launching | Design decision: the AAP does not cover an empty argv, which `subprocess` would otherwise reject with an unhelpful `IndexError` on POSIX | None for current callers | None beyond sign-off |
| 0.5.1, 0.6.1: display through the four-line `_command_text()`; no other helper | New display-only `_display_text()` (`setup.py` L313–337) plus an equivalent inline loop in `run()` escape characters stdout cannot encode | With a strict stdout encoding, logging an undecodable filename would raise `UnicodeEncodeError` and stop a valid launch. One shared helper would add `pipcl` API outside `run()`, which 0.9.1 and 0.9.3 exclude | Two copies to keep in step; display identical for encodable text | Optional consolidation in a later, separately scoped refactor |
| 0.5.1.1, 0.5.1.4, 0.5.1.5: directory display is `_command_text([directory])` / `shlex.quote(mupdf_local)` | Directory text passes through `os.fsdecode()` before quoting (`setup.py` L383, L1005, L1206; `run()` `cwd` display) | `shlex` rejects `pathlib.Path` and bytes, so a valid `Path` directory would raise `TypeError` before the tolerant launch | Display only; widens accepted inputs | None |
| 0.8.2: regression test of "two small functions" | 493-line module: `_setup_findings` (L55–339, about 285 lines) resolves aliases per lexical scope; `test_pipcl_run_argv` adds a launch observer, inert `HOME`/`PATH`, `monkeypatch.chdir` and strict-stream arguments | A file-wide alias map cannot see scoped, class-body, chained or annotated rebindings, and child output alone cannot tell a `pipcl.run` that ignores `prefix` or quotes lists through `/bin/sh` from a correct one | Stronger detection; higher maintenance cost; no committed self-test of the guard | Maintainer review; consider a committed positive control |
| 0.5.2: docstring "documents both forms and `cwd`" (about 15 added lines) | `run()` docstring rewritten (about 103 lines): launchers, display and verbosity gate, `check` scope, `TimeoutExpired`, `caller`/`encoding`/`errors`, multiline joining | Accuracy: the upstream text misdescribed `check=False`, timeouts and line joining | Docstring only; code outside it unchanged | Review wording |
| 0.10.3: native Windows release needs a passing native build and test reaching the SWIG probe and the `git:` probe; other platforms need a workflow run or maintainer acceptance | Linux acceptance only | Not carried out: the validation environment had no Windows, macOS or BSD host, and no CI run exists on the branch | Windows release held; other platforms unverified natively | Section 2.2 High and Medium tasks |

**Platform release clearance (blocks Windows release).** AAP 0.10.3 holds the Windows release until a native build and test reach the SWIG probe (`setup.py` L875–876) and the `git:` checkout-ID probe (L605–622). Every Windows-specific path — `_swig_program()`'s `.exe` search, `list2cmdline` command lines, CreateProcess lookup of `git` — has run only with `pipcl.windows()` stubbed on Linux. Dispatch the `windows-2022` jobs of `.github/workflows/test_multiple.yml` with the default MuPDF and with `-m "git:…"`, then run the macOS jobs and `test_pyodide.yml`. Platforms with no workflow need an explicit maintainer decision.

**Cygwin wrapper environment.** `build_mupdf_windows()` serves both native Windows and Cygwin. Its AAP launch spec passes no environment, but on Cygwin the legacy shell's `cd` refreshed `PWD`, so the delivered code passes a copy of `os.environ` with `PWD` pointing at the MuPDF directory, only on Cygwin and only when `PWD` is inherited (`setup.py` L1006–1018). Native Windows still passes `env=None`, which the boundary check asserts. The maintainer should accept this as parity-preserving or verify it on a Cygwin host before releasing there.

**Duplicated display escape.** The rule that escapes characters stdout cannot encode exists twice: `_display_text()` in `setup.py` and an inline loop in `pipcl.run()`. The `pipcl.run` copy is exercised under strict UTF-8 and `raw_unicode_escape` streams by `test_pipcl_run_argv`; the `setup.py` copy formats every wrapper and branch-probe display, and the boundary check's exact display assertions pass, but no committed test drives it under a strict stream. Consolidating them would add a `pipcl` helper outside `run()`, which this AAP excludes. The maintainer should decide whether to keep two copies or schedule a separate refactor.

**Regression guard size.** The AST guard is about 285 lines of scope resolution (`tests/test_setup_subprocess.py` L55–339) rather than the AAP's "two small functions". It flags every original site in `e68755ff` and seeded rebinding mutants, but it is intricate, and nothing committed proves it still fails on a seeded regression. The maintainer should accept the size and consider adding a positive-control test that avoids the census spellings.

# 6. Risk Assessment

| Risk | Category | Severity | Probability | Mitigation | Status |
|---|---|---|---|---|---|
| A Windows-only failure in the argv launches (CreateProcess lookup of `git`/`swig.exe`, `list2cmdline` quoting, `.exe`-only SWIG policy) breaks native Windows wheel builds | Technical / Integration | High | Medium | Run the `windows-2022` jobs of `test_multiple.yml` before any Windows release (AAP 0.10.3) | Open |
| Packagers relying on removed shell behaviour fail: a `.bat`/`.cmd` SWIG, `$VAR` or backticks in `PYMUPDF_SETUP_MUPDF_REFCHECK_IF`/`TRACE_IF`, a `git.cmd`-only Git install, or an inherited BSD `CXX` with an unclosed quote (now `ValueError`) | Integration | Medium | Low | Communicate the AAP 0.8.3 accepted differences to downstream packagers | Open |
| Helpers outside this scope still compose shell strings: `pipcl.build_extension` (SWIG and compiler commands, raw `PYMUPDF_SETUP_SWIG`), `pipcl.git_get` (`git:` text), `git_items`, `get_soname` | Security | Medium | Low | Accepted by AAP 0.9.2; address in a separate hardening effort | Accepted |
| Native Windows build logs now print the uncommitted `git diff` in the `_build.py is:` dump, as POSIX logs already do | Security / Operational | Medium | Medium | Decide whether CI logs may carry local patches; scrub or restrict logs if not | Open |
| A future edit makes the AST guard vacuous, or adds indirection it does not follow (`getattr`, `functools.partial`, new wrappers), and a shell launch returns unnoticed | Technical / Security | Medium | Low | Review new launch indirection in `setup.py`; add a committed positive control for `_setup_findings` | Open |
| Cygwin, MSYS2, OpenBSD/FreeBSD, GraalPy and macOS Homebrew branches behave differently from their Linux-stub verification | Integration | Medium | Low | Native runs where workflows exist; maintainer acceptance elsewhere | Open |
| `pipcl.run` prefix mode leaves its output pipe unclosed (`ResourceWarning`, fatal under `-W error`) and ignores `timeout=0`; both predate this change | Operational | Low | Low | Track separately; AAP 0.5.2 keeps prefix handling unchanged | Accepted |
| No CI has run on this branch, so hosted-runner differences (toolchain, locale, permissions) are untested | Operational | Medium | Medium | Dispatch the repository workflows on the branch before merge | Open |

# 7. Visual Project Status

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'pie1': '#5B39F3', 'pie2': '#FFFFFF', 'pieStrokeColor': '#B23AF2', 'pieOuterStrokeColor': '#B23AF2'}}}%%
pie title Project Hours Breakdown
    "Completed Work (63h)" : 63
    "Remaining Work (15h)" : 15
```

Remaining hours by priority (15h total, matching Section 2.2):

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'pie1': '#B23AF2', 'pie2': '#A8FDD9', 'pie3': '#FFFFFF', 'pieStrokeColor': '#B23AF2', 'pieOuterStrokeColor': '#B23AF2'}}}%%
pie title Remaining Hours by Priority
    "High (6h)" : 6
    "Medium (8h)" : 8
    "Low (1h)" : 1
```

| Remaining Category | Hours | Priority |
|---|---|---|
| Native Windows build and test gate | 6 | High |
| macOS and Pyodide workflows | 3 | Medium |
| Maintainer review and divergence sign-off | 3 | Medium |
| No-workflow platform acceptance | 2 | Medium |
| Windows build-log diff decision | 1 | Low |

# 8. Summary & Recommendations

The CWE-78 fix is complete in code and verified on Linux. All 18 process launches that `setup.py` composes now pass argv sequences with `shell=False`: the five cited calls became eight direct `subprocess.run` calls with literal `shell=False`, and the thirteen helper calls became twelve `pipcl.run` list calls plus one direct launch for the `git:` checkout-ID probe. `pipcl.run` gained a list/tuple form with `cwd=` while its string form, used by `scripts/` and `pipcl.py` itself, is unchanged. The project stands at **80.8% complete** (63 of 78 hours); every remaining hour is release clearance or owner sign-off, not code.

Verification is strong where it could run. On Python 3.14 a cold wheel build passes the installed-metadata oracle and the full suite passes 392 of 392; the regression module passes 2 of 2; bandit reports no shell-enabled call (five before the fix); the lexical census, `git_info()` parity across six repository states, real-git checks and the launch-boundary recorder all pass; and all three files compile on Python 3.10. No dependency, import or configuration changed, and the diff stays inside the three planned files and their mapped regions.

The remaining gaps are platform clearance and decisions. AAP 0.10.3 holds the Windows release until the `windows-2022` jobs of `test_multiple.yml` pass; macOS and Pyodide have workflows that have not run on this branch; Cygwin, MSYS2, OpenBSD/FreeBSD and GraalPy need maintainer acceptance. Eight divergences are recorded in Section 5.2. Seven are design choices that preserve or strengthen the AAP's intent (Cygwin `PWD` parity, safer list-form logging, empty-argv rejection, encoding-safe and `Path`-tolerant displays, a stronger guard, a fuller docstring); the eighth is the unexecuted platform gate.

**Critical path to production:** (1) dispatch the Windows jobs and resolve any failure; (2) run the macOS and Pyodide workflows; (3) review and sign off Section 5.2; (4) record acceptance for no-workflow platforms; (5) decide how Windows build logs handle the uncommitted diff.

| Success Metric | Target | Current |
|---|---|---|
| Setup-authored launches using argv with `shell=False` | 18 of 18 | 18 of 18 |
| bandit B602/B604/B605 findings in `setup.py` | 0 | 0 |
| Full suite on Linux / Python 3.14 | All pass | 392 of 392 |
| Native Windows build and test | Pass | Not run |

**Production readiness:** ready to merge and release on Linux; not yet releasable on native Windows; other platforms await their workflow runs or maintainer acceptance.

# 9. Development Guide

## 9.1 System Prerequisites

- Linux x86_64 (validated). Native Windows, macOS, BSD and Cygwin builds use the same commands but were not run.
- Python 3.14 with its `-dev` and `-venv` packages (3.14.4 validated); Python 3.10 only for floor syntax checks.
- C/C++ toolchain (`gcc`/`g++`, `make`), `git`, `pkg-config`.
- Network access to PyPI and mupdf.com, unless the MuPDF tarball is already in the repository root.
- About 4 CPU cores and several GB of disk for a cold MuPDF build. No services, databases or ports are needed.

## 9.2 Environment Setup

Run every command from the repository root.

```bash
# Create the project virtual environment (.venv is git-ignored).
python3.14 -m venv .venv
.venv/bin/python -m pip install libclang==18.1.1 swig==4.3.1 pytest==9.2.0 \
    fontTools==4.69.1 pymupdf-fonts==1.0.5 flake8==7.5.0 pylint==4.1.5 \
    codespell==2.4.3 pillow==13.0.0 psutil==7.2.2 requests==2.34.2 bandit==1.9.4

# Start every shell session with these. tests/conftest.py and setup.py find
# pip and swig on PATH; PIPCL_SHOW_ENV=0 stops pipcl printing the environment.
export PATH="$PWD/.venv/bin:$PATH" PIPCL_SHOW_ENV=0 CI=true
```

- Keep SWIG at 4.3.1. SWIG 4.4+ fails on the MuPDF 1.26.12 bindings with `'PyString_FromString' was not declared`. Never run `pip install -U swig`.
- Optional: place `mupdf-1.26.12-source.tar.gz` in the repository root; `setup.py` reuses it instead of downloading.

## 9.3 Build and Install

```bash
export PATH="$PWD/.venv/bin:$PATH" PIPCL_SHOW_ENV=0 CI=true
W=$(mktemp -d)
# --no-build-isolation keeps the pinned SWIG; PYTHON_CPU_COUNT caps make -j.
PYTHON_CPU_COUNT=4 python -m pip wheel -v --no-build-isolation --no-deps -w "$W" .
python -m pip install --force-reinstall --no-deps "$W"/*.whl
```

- Expected output: `pymupdf-1.26.7-cp314-none-linux_x86_64.whl` in `$W`. A cold build takes about 4–6 minutes; a rebuild in the same checkout takes about 7 seconds.
- The build log should contain `Running: cc --version`, `Building MuPDF by running: cd …`, `Finished building mupdf.` and `Running: swig -version`.
- Leave `PYMUPDF_SETUP_DUMMY`, `PYMUPDF_SETUP_URL_WHEEL`, `PYMUPDF_SETUP_MUPDF_BUILD`, `PYMUPDF_SETUP_MUPDF_REBUILD`, `PYMUPDF_SETUP_FLAVOUR` and `PYMUPDF_SETUP_SWIG` unset for the default build.
- Reinstall after every `setup.py` or `pipcl.py` change before running the full suite.

## 9.4 Verification Steps

```bash
export PATH="$PWD/.venv/bin:$PATH" PIPCL_SHOW_ENV=0 CI=true

# Smoke test: expect "1.26.7 1.26.12", then the CLI usage text.
python -c "import pymupdf; print(pymupdf.VersionBind, pymupdf.VersionFitz)"
pymupdf --help

# Regression module, no wheel needed: expect "2 passed".
python -m pytest -q --noconftest -p no:cacheprovider tests/test_setup_subprocess.py

# Scanner: expect no output and exit 0.
bandit -q -t B602,B604,B605 setup.py

# Python 3.10 floor: expect exit 0.
python3.10 -m py_compile setup.py pipcl.py tests/test_setup_subprocess.py

# Full suite on the installed wheel: expect "392 passed" in about 90 s.
python -m pytest -v --tb=short tests
```

The AAP §0.10.1 acceptance scripts (`lexical.sh`, `check_setup_subprocess.py`, `build_check.sh`) are kept outside the checkout. Save them to a directory of your choice, set `CHECKS_DIR` to it, and run:

```bash
export PATH="$PWD/.venv/bin:$PATH" PIPCL_SHOW_ENV=0 CI=true
bash "$CHECKS_DIR/lexical.sh"                           # LEXICAL AND CENSUS OK
python "$CHECKS_DIR/check_setup_subprocess.py" "$PWD"   # PARITY OK, GIT CHECKS PASSED, BOUNDARY CHECKS PASSED
# Release gate: cold build, metadata oracle, full suite. Expect METADATA OK and 392 passed.
rm -rf mupdf-1.26.12-source src/build && PYTHON_CPU_COUNT=4 bash "$CHECKS_DIR/build_check.sh"
```

## 9.5 Example Usage

```bash
export PATH="$PWD/.venv/bin:$PATH" PIPCL_SHOW_ENV=0
python -c "import pipcl; pipcl.run(['echo', 'a;b', '\$HOME'], cwd='tests')"
# <string>:1:<module>(): Running: cd tests && echo 'a;b' '$HOME'
# a;b $HOME                      <- arguments arrive literally; no shell ran

python -c "import pipcl; print(pipcl.run('echo one && echo two', capture=1), end='')"
# one
# two                            <- the string form still uses a shell

python -c "import pipcl; pipcl.run([])"
# ValueError: command list/tuple must not be empty.
python -c "import pipcl; pipcl.run(['echo', 1])"
# TypeError: command list/tuple item 1 must be str, not int.
```

## 9.6 Troubleshooting

- **`'PyString_FromString' was not declared` during the build** — SWIG 4.4+ was used. Reinstall `swig==4.3.1` and build with `--no-build-isolation`; an isolated build fetches the latest SWIG.
- **Build oversubscribes the CPU (`make -j 56`)** — set `PYTHON_CPU_COUNT=4` (Python 3.13+) on the build command.
- **Environment variables printed at build start** — export `PIPCL_SHOW_ENV=0`.
- **`ModuleNotFoundError: pymupdf` in the full suite** — the wheel is not installed; run the install step in 9.3.
- **`Cannot find SWIG executable …` or `PYMUPDF_SETUP_SWIG must name a .exe on Windows`** — on native Windows the probe accepts only an existing `.exe` named directly or found in `PATH`; point `PYMUPDF_SETUP_SWIG` at `swig.exe`.
- **`ValueError` at the C++ compiler probe on OpenBSD/FreeBSD** — the inherited `CXX` is not a complete shell word list (unclosed quote or trailing backslash); fix the variable.
- **Harmless `_distutils_hack` traceback from a system interpreter** — ignore it; the venv interpreter does not print it.
- **About 220 untracked files after the suite** (`foo.*`, `*.pdf`, `tests/test_*_out*`, `tests/cache/`) — clean them with:

```bash
git clean -fdq -e .venv -e tests/test_setup_subprocess.py -e mupdf-1.26.12-source -e mupdf-1.26.12-source.tar.gz
```

Commit only intended files by explicit path (for example `git add setup.py pipcl.py tests/test_setup_subprocess.py`); `mupdf-1.26.12-source*`, wheels and test outputs must never be committed.

# 10. Appendices

## A. Command Reference

| Purpose | Command (from the repository root, venv on `PATH`) |
|---|---|
| Create venv | `python3.14 -m venv .venv` |
| Session environment | `export PATH="$PWD/.venv/bin:$PATH" PIPCL_SHOW_ENV=0 CI=true` |
| Build wheel | `PYTHON_CPU_COUNT=4 python -m pip wheel -v --no-build-isolation --no-deps -w "$W" .` |
| Install wheel | `python -m pip install --force-reinstall --no-deps "$W"/*.whl` |
| Smoke test | `python -c "import pymupdf; print(pymupdf.VersionBind, pymupdf.VersionFitz)"` and `pymupdf --help` |
| Regression module | `python -m pytest -q --noconftest -p no:cacheprovider tests/test_setup_subprocess.py` |
| Full suite | `python -m pytest -v --tb=short tests` |
| Scanner | `bandit -q -t B602,B604,B605 setup.py` |
| Floor compile | `python3.10 -m py_compile setup.py pipcl.py tests/test_setup_subprocess.py` |
| Clean test artifacts | `git clean -fdq -e .venv -e tests/test_setup_subprocess.py -e mupdf-1.26.12-source -e mupdf-1.26.12-source.tar.gz` |
| Review the change | `git diff e68755ff -- setup.py pipcl.py tests/test_setup_subprocess.py` |

## B. Port Reference

No network ports, services or databases are used; the build backend runs entirely as local processes.

## C. Key File Locations

| Path | Role |
|---|---|
| `setup.py` | PEP 517 backend: `_command_text` (L306), `_display_text` (L313), `_swig_program` (L340), `_git_get_branch` (L381), `git_info` (L475), `git_patch` (L528), `git:` checkout-ID probe (L599–622), SWIG probe (L875–876), `build_mupdf_windows` (L934), `build_mupdf_unix` (L1043) |
| `pipcl.py` | Build helpers; `run()` (L2259) holds the list/tuple argv form |
| `tests/test_setup_subprocess.py` | AST guard `_setup_findings` (L55) and tests `test_setup_subprocess_no_shell` (L340), `test_pipcl_run_argv` (L364) |
| `pyproject.toml` | Declares the in-tree backend |
| `pytest.ini` | Collects `tests/test_*.py` |
| `.github/workflows/test_multiple.yml` | Hosted matrix including the `windows-2022` release gate and macOS jobs |
| `.github/workflows/test_pyodide.yml` | Pyodide cross-build workflow |
| `scripts/test.py`, `scripts/gh_release.py` | Developer and release drivers that call `pipcl.run` in string form |

## D. Technology Versions

| Component | Version |
|---|---|
| Python (build and suite) | 3.14.4 |
| Python (floor syntax check) | 3.10 |
| PyMuPDF / MuPDF | 1.26.7 / 1.26.12 |
| SWIG | 4.3.1 (pinned; 4.4+ unsupported) |
| libclang | 18.1.1 |
| pytest | 9.2.0 |
| bandit | 1.9.4 |
| flake8 / codespell | 7.5.0 / 2.4.3 |
| pylint | 4.1.5 pinned at setup; `tests/conftest.py` upgrades test packages, so 4.2.0 was in use during the suite run |
| gcc / g++ | 15.2 |

## E. Environment Variable Reference

| Variable | Effect |
|---|---|
| `PIPCL_SHOW_ENV` | `0` stops `pipcl.show_system()` printing the inherited environment |
| `PIPCL_VERBOSE` | Log level; `Running:` lines appear at level 1 (default) and above |
| `PYTHON_CPU_COUNT` | Caps the MuPDF `make -j` value (Python 3.13+) |
| `PYMUPDF_SETUP_SWIG` | SWIG program for the version probe (dequoted, one executable; `.exe` only on native Windows); passed unchanged as `--swig` to the Unix MuPDF build and to the extension build |
| `PYMUPDF_SETUP_MUPDF_BUILD` | MuPDF source: local path, URL or `git:…` text |
| `PYMUPDF_SETUP_MUPDF_REBUILD` | `0` logs the wrapper command (`would have run:`) instead of building MuPDF |
| `PYMUPDF_SETUP_MUPDF_REFCHECK_IF`, `PYMUPDF_SETUP_MUPDF_TRACE_IF` | Passed literally as `--refcheck-if` / `--trace-if`; shell expansion no longer applies |
| `PYMUPDF_SETUP_DEVENV`, `PYMUPDF_SETUP_MUPDF_VS_UPGRADE` | Windows `devenv` location (enclosing quotes stripped) and `--vs-upgrade 1` |
| `PYMUPDF_SETUP_FLAVOUR`, `PYMUPDF_SETUP_DUMMY`, `PYMUPDF_SETUP_URL_WHEEL` | Package flavour, dummy build and prebuilt-wheel shortcut; leave unset for the default build |
| `CXX` (OpenBSD/FreeBSD) | Split as POSIX shell words without expansion, then `c++` appended, for the compiler probe |

## F. Developer Tools Guide

- **Reviewing a new launch in `setup.py`:** pass a list or tuple, write `shell=False` literally at direct `subprocess` calls, and never pass `shell=` to `pipcl.run`. `test_setup_subprocess_no_shell` enforces this for the spellings and aliases it recognises; it does not follow `getattr`, `functools.partial` or new wrapper functions, so review those by hand.
- **Diagnosing a launch:** argv commands log `Running: [cd <dir> && ]<argv>` using `shlex.join` (or `list2cmdline` on native Windows). The text is diagnostic only and is never executed.
- **Per-change builds:** reusing an already built `mupdf-1.26.12-source/` tree makes rebuilds take seconds; use a cold build (`rm -rf mupdf-1.26.12-source src/build`) for release validation, because a reused tree hides C-flag changes.
- **Lint:** `tests/test_flake8.py` and `tests/test_pylint.py` cover `src/` only; `setup.py` and `pipcl.py` are not linted by the suite.

## G. Glossary

| Term | Meaning |
|---|---|
| CWE-78 | OS command injection: building a shell command from data so that metacharacters become syntax |
| argv | A program plus its arguments as separate list elements, run without a shell |
| `pipcl.run` list/tuple form | The `pipcl.run` mode that runs an argv with `shell=False` and an optional `cwd=` |
| Boundary check | Verification that replaces `subprocess.run` with a recorder and asserts each launch's argv, `cwd`, environment and `shell` value |
| Parity check | Comparison of `git_info()` results between the pre-fix revision `e68755ff` and the fixed tree |
| Census | The list of tracked `*.py` files containing shell-launch spellings; expected to be exactly 18 files |
| Release gate | AAP 0.10.3 requirement that a platform's native build and test pass before that platform is released |
