#!/bin/sh
# Copyright (C) 2026 Gregory Casamento <greg.casamento@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
# Check out, build, and install every repository in repositories.json.
set -eu
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 "$script_dir/nu-gap" all "$@"
