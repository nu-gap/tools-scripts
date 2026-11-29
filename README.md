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
./tools-scripts/build-install-all.sh --root ~/src/nu-gap --jobs 4 --sudo
```

`--sudo` elevates only installation commands; omit it if install destinations
are already writable. GNUstep Make projects use their own install targets and
configured destinations. ManOpen's application, command-line tool, and manual
page are copied to the GNUstep LOCAL application, tool, and manual directories.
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
