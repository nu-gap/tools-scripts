# Checkout, build, and update

Keep `tools-scripts` inside the `nu-gap` workspace alongside its repositories.
Run these commands from `nu-gap`, or invoke the script by its absolute path
from any directory:

```sh
./tools-scripts/nu-gap checkout
./tools-scripts/nu-gap build -j 2
./tools-scripts/nu-gap update
```

Use `--root /path/to/nu-gap` or `NU_GAP_WORKSPACE_ROOT` for another workspace.
For a fresh checkout, copy the entire `tools-scripts` directory into the new
workspace and run `checkout`. Python 3.9 or newer and Git are required.
New clones default to SSH, including GitHub submodules; `--transport https`
explicitly selects HTTPS instead.
Updates use the existing nu-gap remote URL unless `--transport` is specified.

`checkout` clones missing repositories and submodules. It preserves existing
checkouts, local changes, and branches, and rejects unrelated directories.

`update` fetches the current branch's upstream branch from nu-gap and
fast-forwards only. It does not change remotes, switch branches, stash, reset,
or create merge commits. Local edits and untracked build output are allowed;
Git refuses a fast-forward if it would overwrite local work. Merge autostashing
is disabled. Repositories Git cannot fast-forward safely are reported as
**skipped**, separately from successes and failures. Reconcile divergent history
or overlapping edits before retrying them. Fetch and submodule errors remain
failures. Skips are listed in the summary but do not cause a nonzero exit.

`build` uses the configured GNUstep installation, skips Berkelium, builds libraries first,
configures netclasses and PDFKit when needed, and uses ManOpen's `build.sh`.
It builds Oresme's framework and examples and supplies the new sibling
dependency paths to Grr and TalkSoup. This command does not install software.
Each make build runs `make clean` first; ManOpen removes its generated `build`
directory before building. A clean failure prevents that repository's build.
GNUstep Make, Base, GUI, an Objective-C compiler, and each project's external
development dependencies must already be available. ManOpen needs `buildtool`.
Use each component's README/INSTALL for dependency details. Legacy source
imports can still have missing dependencies or compiler incompatibilities;
these failures are reported rather than skipped.

Each command processes every manifest entry and returns nonzero if any fails.

```sh
./tools-scripts/nu-gap list
./tools-scripts/nu-gap checkout --root /tmp/new-nu-gap --dry-run
./tools-scripts/nu-gap build --dry-run
python3 -m unittest discover -s tools-scripts/tests -v
```

Dry runs print commands without modifying files. Build/update still inspect
existing checkouts. `repositories.json` is the explicit project inventory and
build order. Add future repositories there. It covers the 59 source repositories
found in the organization on 2026-11-22 plus the existing apps-notes and
apps-processmonitor checkouts. Resound uses `gnustep-port` for fresh checkouts
because its default branch retains the original Rhapsody application. The
website is excluded.

The former `NeXTspim` checkout is now `apps-nextspim`, matching its repository
name. The independent legacy `gap` tree and GNUstep core checkouts remain in
their original locations. Repository licenses are unchanged; these scripts
are GPL-3.0-or-later (see COPYING).

## Build validation (2026-11-22)

An incremental build with the configured Clang/GNUstep Make 2.9.3 installation
completed 56 of 61 repositories. These five remain blocked by component issues:

| Repository | Build failure |
| --- | --- |
| libs-berkelium | Missing `berkelium/Berkelium.hpp` |
| apps-flexisheet | Missing `Application/WebView.m` build input |
| apps-mpdcon | Missing `SQLClient/SQLClient.h` |
| apps-resound | Missing `SndKit/SndKit.h` |
| apps-vespucci | Missing `WebKit/WebPreferences.h` |

No installation or GUI launch was performed by this build validation.
