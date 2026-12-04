#!/usr/bin/env bash
# Leave modified files, backups, user state and lab directories untouched.
set -euo pipefail
case ${1:-} in
    --help|-h) printf 'Usage: ./uninstall.sh\nRemove only unchanged managed files from ~/.local. Requires Python 3.\n'; exit 0 ;;
esac
[[ $# == 0 ]] || { printf 'Usage: ./uninstall.sh\n' >&2; exit 2; }
exec python3 - <<'PY'
import hashlib
import json
import os
from pathlib import Path

import re
import sys

prefix = Path(os.environ['HOME']) / '.local'
state = prefix / 'share/clab-workspace/install-manifest.json'


def linked(path):
    return any(p.is_symlink() for p in (path, *path.parents) if p != prefix.parent)


if linked(state):
    sys.exit('Refusing symlinked installation manifest or parent')
if not state.exists():
    print('No installation manifest; nothing removed.')
    raise SystemExit(0)
try:
    manifest = json.loads(state.read_text())
except (ValueError, OSError) as exc:
    sys.exit('Cannot read installation manifest: ' + str(exc))
fixed = {'bin/clab-workspace', 'bin/clab-new', 'libexec/clab-console',
         'bin/clab-workspace-uninstall', 'share/clab-workspace/README.md',
         'share/bash-completion/completions/clab-workspace',
         'share/zsh/site-functions/_clab-workspace', 'share/zsh/site-functions/_clab-new'}
if not isinstance(manifest, dict):
    sys.exit('Invalid installation manifest')
for rel, expected in manifest.items():
    path = Path(rel)
    allowed = rel in fixed or rel.startswith(('share/clab-workspace/docs/', 'share/clab-workspace/templates/'))
    if (not allowed or path.is_absolute() or str(path) != rel
            or any(p in ('.', '..', 'state', 'logs') or p.startswith('.') for p in path.parts)
            or not isinstance(expected, str) or not re.fullmatch('[a-f0-9]{64}', expected)):
        sys.exit('Unsafe installation manifest entry: ' + rel)
remaining = {}
for rel, expected in manifest.items():
    path = prefix / rel
    if linked(path):
        remaining[rel] = expected
        print('Preserved symlinked path: ' + str(path))
        continue
    if not path.exists():
        continue
    if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected:
        path.unlink()
        print('Removed ' + str(path))
    else:
        remaining[rel] = expected
        print('Preserved changed file: ' + str(path))
# Keep the original manifest if anything was preserved; absent paths are safe
# to revisit on rerun. Never rewrite a possibly hardlinked metadata inode.
if not remaining:
    state.unlink()
PY
