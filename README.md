# Workspace scripts

For separate checkout, build, and update commands, see [COMMANDS.md](COMMANDS.md).

Run `./tools-scripts/build-install-all.sh` to clone missing repositories from
the nu-gap GitHub organization, then clean, build, and install repositories
in `repositories.json` order. Berkelium is checked out but excluded from builds
and installation. Libraries are installed before applications
and their examples. Existing checkouts and their current branches are kept;
use `./tools-scripts/nu-gap update` separately to apply safe fast-forward updates, preserving local work.

Requires Python 3.9+, Git, GNUstep Make/Base/GUI, the projects' development
dependencies, and `buildtool` for ManOpen. The script loads the configured
GNUstep environment using `gnustep-config` or `GNUSTEP_MAKEFILES`.

```sh
./tools-scripts/build-install-all.sh --dry-run
./tools-scripts/build-install-all.sh --sudo
```

The installer sets `GNUSTEP_INSTALLATION_DOMAIN=LOCAL` for GNUstep Make
projects. ManOpen also uses the LOCAL application, tool, and manual directories.
Run `gnustep-config --variable=GNUSTEP_LOCAL_APPS` to check the destination.
On a standard GNUstep layout this is `/usr/GNUstep/Local/Applications`.

Use `--sudo` when the LOCAL directories are root-owned. It elevates only
installation commands. Run the script itself as your regular account.

New checkouts use SSH, including GitHub submodule clones; `--transport https`
explicitly selects HTTPS. `--make gmake` selects
another make executable. Updates preserve the existing nu-gap remote URL unless
`--transport` is explicitly supplied. `--help` lists all options.

Each build directory runs `make clean` before building. ManOpen removes its
generated `build` directory before running `build.sh`. Cleaning is also enabled
for `nu-gap build`. If cleaning fails, that repository is not built or installed.

The script continues with the remaining repositories after a failure, prints
a failure summary, and exits nonzero if any checkout, build, or installation
fails. A failed build is never installed. Dry runs print planned commands
without cloning, building, or installing, including for an empty workspace.

## Additional prerequisites for LOCAL installation

- FlexiSheet needs GNUstep WebKit with `WebView` support for
  `loadHTMLString:baseURL:`. Vespucci uses SimpleWebKit, which provides
  `WebPreferences` and `WebFrame`.
- MPDCon needs libmpdclient headers and libraries, GNUstep Performance,
  and SQLClient with SQLite support. Build Performance before SQLClient
  using the same GNUstep installation as MPDCon. If optional Java wrappers
  fail to build, pass `JAVA_WRAPPER_NAME=` to both make commands.
- Resound needs MKPerformSndMIDI and SndKit. With its MusicKit submodule
  checked out and the PortAudio, PortMidi and libsndfile development packages
  installed, follow the instructions in `apps-resound/docs/GNUSTEP_BUILD.md`.
  Install both frameworks in the LOCAL domain before building Resound.

The installer does not download these dependencies. A successful install
reports Berkelium as skipped because the manifest excludes it from builds.
