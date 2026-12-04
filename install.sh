#!/usr/bin/env bash
# Fixed user-local package, no dependency installation or shell startup edits.
set -euo pipefail
case ${1:-} in
    --help|-h) printf 'Usage: ./install.sh [--force]\nInstall under ~/.local. Requires Python 3; no shell dotfiles are edited.\n'; exit 0 ;;
esac
[[ $# == 0 || ( $# == 1 && $1 == --force ) ]] || { printf 'Usage: ./install.sh [--force]\n' >&2; exit 2; }
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
exec python3 - "$root" "${1:-}" <<'PY'
import hashlib
import json
import os
from pathlib import Path
import sys

source = Path(sys.argv[1])
prefix = Path(os.environ['HOME']) / '.local'
files = {
    'bin/clab-workspace': 'bin/clab-workspace',
    'bin/clab-new': 'bin/clab-new',
    'bin/clab-workspace-uninstall': 'uninstall.sh',
    'share/bash-completion/completions/clab-workspace': 'completions/bash/clab-workspace',
    'share/zsh/site-functions/_clab-new': 'completions/zsh/_clab-new',
    'libexec/clab-console': 'libexec/clab-console',
    'share/zsh/site-functions/_clab-workspace': 'completions/zsh/_clab-workspace',
    'share/clab-workspace/README.md': 'README.md',
}
for tree in ('docs', 'templates'):
    for path in sorted((source / tree).rglob('*')):
        rel = path.relative_to(source)
        if any(part.startswith('.') or part in ('logs', 'state') for part in rel.parts):
            continue
        if path.is_symlink():
            sys.exit('Refusing source symlink: ' + str(path))
        if path.is_file():
            files['share/clab-workspace/' + str(rel)] = str(rel)
import shutil
import tempfile


def check_path(path, base, is_file=False):
    # Never follow target/source symlinks, including dangling links or parents.
    current = path
    while True:
        if current.is_symlink():
            sys.exit('Refusing symlink: ' + str(current))
        if current == base:
            break
        current = current.parent
    if path.exists() and (not path.is_file() if is_file else not path.is_dir()):
        sys.exit('Unexpected file type: ' + str(path))


for rel, src in files.items():
    check_path(source / src, source, is_file=True)
    check_path(prefix / rel, prefix, is_file=True)
    check_path((prefix / rel).parent, prefix)
check_path(prefix / 'share/clab-workspace/install-manifest.json', prefix, is_file=True)
check_path(prefix / 'share/clab-workspace/backups', prefix)
payload = {rel: (source / src).read_bytes() for rel, src in files.items()}
manifest = {rel: hashlib.sha256(data).hexdigest() for rel, data in payload.items()}
payload['share/clab-workspace/install-manifest.json'] = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
conflicts = [rel for rel, data in payload.items()
             if (prefix / rel).exists() and (prefix / rel).read_bytes() != data]
if conflicts and sys.argv[2] != '--force':
    sys.exit('Refusing to overwrite different files (use --force for backups): ' + ', '.join(conflicts))
if conflicts:
    backup_parent = prefix / 'share/clab-workspace/backups'
    backup_parent.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix='install-', dir=backup_parent))
    for rel in conflicts:
        saved = backup / rel
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(prefix / rel, saved)
    print('Backups: ' + str(backup))
for rel, data in payload.items():
    target = prefix / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    mode = 0o755 if rel.startswith(('bin/', 'libexec/')) else 0o644
    if not target.exists() or target.read_bytes() != data or target.stat().st_mode & 0o777 != mode:
        # Atomic replacement also avoids changing unrelated hardlinked files.
        fd, temporary = tempfile.mkstemp(prefix='.clab-install-', dir=target.parent)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(data)
                os.fchmod(stream.fileno(), mode)
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
print('Installed clab-workspace under ' + str(prefix))
PY
