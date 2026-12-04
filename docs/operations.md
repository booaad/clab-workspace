# Workspace operations

## Discovery and lifecycle boundaries

```sh
clab-workspace --list
clab-workspace LAB_NAME
```

The launcher reads local Docker Containerlab labels, management addresses, kind,
image and absolute topology paths. Docker socket access and readable topology
files are required. It does not call deploy/start/stop/restart or configure nodes.
Only explicit `containerlab deploy/destroy` commands change lab lifecycle.

Inside Herdr, a launcher uses its inherited session. From an ordinary SSH shell,
it creates/reuses a dedicated `network-labs` server and attaches when interactive.
Noninteractive execution builds the layout but does not attach a TUI. A per-user
lock serializes builds. Existing exact-name workspaces are focused without
injecting new commands or rearranging their panes.

A stopped node is listed but its console helper refuses to start it. A workspace
record with `phase=complete` means the layout commands completed, not successful
login, network readiness or device health.

## Layout

Up to four devices per tab; four form a 2×2 grid. Additional devices get numbered
tabs. Router and endpoint categories each have at least one tab; an empty category
is a labeled host shell. Management and Troubleshooting each have two host shells
in the topology directory. Captures/traffic generators never start automatically.

| Kind/image | Implemented console |
| --- | --- |
| `cisco_iol` | `docker attach` with signal proxy disabled |
| `arista_ceos`, `ceos` | `docker exec … Cli` |
| `nokia_srlinux`, `srl` | `docker exec … sr_cli` |
| Linux image matching frr/quagga | `docker exec … vtysh` |
| Other Linux | Bash login shell when present, otherwise sh |
| Host/selected traffic generators | sh |
| Other kinds | SSH to the discovered management IP |

These are adapters, not proof that every image variant works. For IOL, press Enter
for a prompt; detach with Ctrl-P then Ctrl-Q, not Ctrl-C. Native attach can share
one console between clients: avoid simultaneous typing. Unknown images without
a suitable shell/CLI need a manually verified adapter.

SSH matches the long container name against existing SSH config and substitutes
the discovered address with `Hostname`. User, keys, agent, proxies and host-key
policy remain yours. Host-key lookup follows OpenSSH configuration; this is not
a forced HostKeyAlias. Verify unfamiliar keys independently instead of disabling
checking. No passwords are saved by this project.

## Navigation with the optional example configuration

Press Ctrl-B, release it, then:

| Key | Action |
| --- | --- |
| `?` | Active binding help |
| `q` | Detach while keeping terminals alive |
| `w` | Workspace picker |
| `c` | New tab |
| `n` / `p` | Next / previous tab |
| `1`…`9` | Select tab |
| `v` / `-` | Split right / down |
| `h` / `j` / `k` / `l` | Focus left / down / up / right |
| `z` | Maximize / restore pane |
| `r` | Resize mode |
| Shift-P | Rename pane |
| `x` | Close pane; this terminates its terminal |
| Shift-T | Rename tab |

Mouse drag selects; split borders resize. Clipboard transport depends on the
outer terminal. Scrollback is capped in bytes, allocated as used. Reattach with
`herdr --session network-labs` after SSH loss. Do not stop a server to detach.
A host/server restart is not equivalent to an SSH disconnect.

## Add, remove and repair consoles

Topology changes, missing panes and partial builds are intentionally not silently
reconciled. Re-running the launcher only reuses the workspace. In a host-shell
pane you can split/name a new pane and enter the documented connection command:

```sh
docker exec -it YOUR_LINUX_CONTAINER sh
```

Or use a native Herdr command from inside a managed host shell:

```sh
herdr pane split --current --direction right --cwd "$PWD" --no-focus
```

Use the returned pane identifier for any later rename/run command. Never paste
host-shell commands into a device console. To remove a console, detach/logout
first, then close just that pane. This does not destroy a node.

To rebuild a partial/stale workspace, first save wanted host-shell work and
explicitly close only that lab's workspace through Herdr. Then rerun the launcher.
This terminates the workspace's terminals; it does not destroy its containers.

## Diagnostics

```sh
docker info
clab-workspace --list
herdr --version
containerlab version
```

Inside Herdr use `herdr workspace list`; outside use
`herdr --session network-labs workspace list`. An incompatible/unreachable existing
server is a diagnostic condition, not permission for the launcher to restart it.
Inspect `~/.config/herdr/network-labs-launch.log` and
`~/.config/herdr/clab-workspaces/` for launch/build records. Logs/records may expose
private topology paths and addresses; do not commit them.

Missing dependency: put the actual binary on PATH. Missing lab: deploy it on this
host and use the exact LAB column name. Missing topology: restore the original
readable source path; Docker labels can outlive a moved checkout. Failed console:
check actual container state, image-specific console and SSH settings, then retry
manually. See [setup](setup.md) for reinstall/removal and [security](security.md)
for access boundaries.
