# Windows completion checks for Freefall 0.6.0

This branch combines four independent patches for review. Each issue links to the individual change, which can be tested on its own.

| Report | Expected behavior | Commit |
| --- | --- | --- |
| [#3728](https://github.com/walidboulanouar/freefall/issues/3728) | Skip disabled buttons during the written completion check | [ba414d0](https://github.com/Prome086-alt/freefall/commit/ba414d0b28eef3423ce91295e66bb9a4c37f79a4) |
| [#3730](https://github.com/walidboulanouar/freefall/issues/3730) | Distinguish browser bars from email and delivery fields | [e6b4710](https://github.com/Prome086-alt/freefall/commit/e6b4710971f2fbd1ddf2f9f34e9258e5d1097731) |
| [#3729](https://github.com/walidboulanouar/freefall/issues/3729) | Identify the successful shortcut when later typing is refused | [81703e5](https://github.com/Prome086-alt/freefall/commit/81703e5c9709fc9fd50b8d78e4fbbde0891332e2) |
| [#3731](https://github.com/walidboulanouar/freefall/issues/3731) | Refresh the table after Ctrl+V and Ctrl+Shift+V | [c601093](https://github.com/Prome086-alt/freefall/commit/c60109386b276c0d1fded67cc25c6e73e77952e4) |

## Compare on Windows

Use an interactive Windows x64 desktop with the .NET Framework 4 compiler, Python 3.12 and the project's Python test dependencies already available. Run the commands from the root of this branch. The second checkout must be an unmodified, trusted copy of the release.

```powershell
git worktree add --detach ../freefall-base-060 fa158a33c32015ba89e0bc81e23e38678ca09824
python -I -B evidence/windows-completion/check.py --compare ../freefall-base-060
```

To check just this branch, omit `--compare ../freefall-base-060`. The exit status reports the result for the current checkout. A setup error ends the run.

The probe compiles a temporary WinForms fixture. It reads seven sets of control names, types, values and enabled states through Windows UI Automation using only its own handles. The transparent form ignores clicks and the probe fails on activation. It maps the two control types into Freefall rows and feeds the same samples to both Python checkouts. They run in separate processes. No screenshots, clipboard access, keystrokes, network requests or changes to other applications are needed.

The form supplies real UIA data. The Ctrl+T result, refused typing and next-tick Ctrl+V observation are simulated. This checks the Python decision logic. A live Windows client, a real browser and a model are outside this probe.

## Observed results

| Check | v0.6.0 | Combined |
| --- | ---: | ---: |
| Fixture decisions | 3/10 | 10/10 |
| Focused pytest cases | 7/30 | 30/30 |

To reproduce the focused suite with the source tree on the Python path, run the following from this branch. For the baseline, copy only the four test files into the release checkout and repeat the test command there with that checkout's `src` on the path.

```powershell
$env:PYTHONPATH = (Resolve-Path ./src).Path
python -B -m pytest -p no:cacheprovider tests/test_disabled_commit_button.py tests/test_windows_address_rows.py tests/test_windows_focus_shortcuts.py tests/test_done_after_paste.py
```
