# Contributing

Keep the workflow small: authored topology/configuration in Git, runtime state
outside it, and explicit lifecycle commands. A new console adapter needs a kind/
image-specific command, an offline command-boundary regression, and an honest
statement about actual image testing. Never include licensed binaries or secrets.

On Linux install Python 3.11+ with PyYAML, Bash, jq, Zsh and ShellCheck, then run:

```sh
python3 -m unittest discover -s tests -v
for script in bin/clab-workspace libexec/clab-console bin/clab-new install.sh uninstall.sh; do
  bash -n "$script"
done
shellcheck bin/clab-workspace libexec/clab-console bin/clab-new install.sh uninstall.sh completions/bash/clab-workspace
zsh -n completions/zsh/_clab-workspace
zsh -n completions/zsh/_clab-new
git diff --check
```

Use a disposable HOME for installer tests. Unit tests use explicit fake Docker/
Herdr executables; they must never manipulate an active user's terminals or labs.
For live acceptance, use a unique disposable lab, record existing container state,
verify ping and console access, and destroy only the test topology afterward.
Never give CI privileged access to a personal lab host. Document checks that were
not performed; syntax and fixture tests are not live vendor-console acceptance.

Before a release, review the complete staged diff and tracked file list for
secrets/generated artifacts, test installation into a clean HOME, run all checks,
and verify the remote commit and CI. A maintainer can make this private template
public only after review; no workflow changes repository visibility automatically.
