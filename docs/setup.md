# Setup on a Linux lab host

## Prerequisites

Run this on the machine hosting Docker/Containerlab, not just your laptop.
You need an existing Linux environment; this repository does not provision VMs,
install Docker, grant group membership or change host networking.

1. Install Docker Engine from its official instructions for your distribution.
2. Install Containerlab using its official installation guide.
3. Install Herdr from its official release/installation instructions.
4. Install Bash 4+, Python 3, Git, jq and util-linux (`flock`). On Debian/Ubuntu,
   the ordinary package prerequisites can be installed with:

```sh
sudo apt-get update
sudo apt-get install -y bash python3 git jq util-linux
```

Official links are collected in [references](references.md). Read installation
scripts before executing them. Docker socket access is effectively root-equivalent;
use only a lab host you control, and follow your existing access policy.

Check prerequisites before proceeding:

```sh
export PATH="$HOME/.local/bin:$PATH"
bash --version
python3 --version
command -v jq flock docker containerlab herdr
docker info
containerlab version
herdr --version
```

Docker must work as the same ordinary user that launches Herdr. If it only works
under sudo, fix access through your host's documented policy rather than running
the whole console workflow as root. Never chmod the Docker socket world-writable.

## Install this project

Clone this project onto your Linux lab host (see [Start here](../README.md#start-here)),
inspect it, and run from the clone's root. You do not need to create your own
GitHub repository:

```sh
./install.sh
export PATH="$HOME/.local/bin:$PATH"
clab-workspace --help
clab-new --help
```

The installer copies tools into `~/.local/bin` and `~/.local/libexec`, support
files under `~/.local/share/clab-workspace`, and completions under user-local
share directories. It does not edit shell dotfiles, install dependencies, configure
SSH, or replace Herdr settings. Add the PATH export to your existing shell setup
if needed. Reinstalling identical files is harmless; conflicting files are refused.
Read the reported conflict before using `./install.sh --force`, which saves replaced
files in a uniquely named backup directory and prints its location.

## Optional Bash completion

After loading your distribution's normal Bash completion setup, source:

```sh
source "$HOME/.local/share/bash-completion/completions/clab-workspace"
```

Your distribution may load that location automatically. Lab names are queried
from Docker metadata; completing an argument never creates a workspace.

## Optional Zsh completion

Before your existing `compinit` or Oh My Zsh initialization, add:

```zsh
fpath=("$HOME/.local/share/zsh/site-functions" $fpath)
```

Keep your existing initialization; do not add a second `compinit` to Oh My Zsh.
For plain Zsh without any completion initialization, add `autoload -Uz compinit`
and `compinit` after setting fpath. Start a new host shell, not a device console.
Herdr's own completion is separate: generate it with `herdr completion zsh` or
`herdr completion bash` according to upstream docs and your shell setup.

## Optional Herdr layout/key preferences

Review `examples/herdr/config.toml`. It enables mouse interaction, a Ctrl-B prefix,
readable titles and a 50,000,000-byte per-pane scrollback cap. It intentionally
leaves shell selection to Herdr instead of forcing Zsh.

If you have no Herdr config, copy it without overwriting an existing file:

```sh
mkdir -p "$HOME/.config/herdr"
cp -i examples/herdr/config.toml "$HOME/.config/herdr/config.toml"
```

For an existing config, merge only the wanted settings manually after making a
backup. From a Herdr host-shell pane, reload with `herdr server reload-config`.
Startup-only settings may require new panes. Never stop a busy server just to
apply cosmetic preferences. Shortcuts in [operations](operations.md) refer to this
optional example; unmodified upstream bindings may differ.

## Updating and removal

Review upstream changes before pulling updates into your local clone. Re-run the
installer to apply reviewed tool changes, using `--force` only when intentional.
You can keep your labs locally; a separate lab directory (for example,
`clab-new my-lab --directory ~/labs`) keeps authored labs apart from tool updates.
Local Git commits or a separate online repository are optional.

```sh
./uninstall.sh
```

Removal preserves modified installed files, labs, Herdr configuration, workspaces,
logs and console processes. It does not destroy any Containerlab lab. Remove any
manually added PATH/completion lines yourself if no longer needed. Backups are
not automatically restored: use the printed backup directory and restore only
specific files you intend to revert.
