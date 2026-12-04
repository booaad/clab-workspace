# clab-workspace

A Containerlab starter kit with persistent Herdr device consoles.
Clone this repository, deploy the included two-host lab, then create your own
labs without rebuilding the terminal workflow. No separate online repository
is required.

```text
Your lab repository                  Your Linux lab host
  labs/<name>/<name>.clab.yml  --->   Containerlab + Docker
                                            |
                                    clab-workspace <name>
                                            |
                                    Herdr workspace
                                    ├─ Routers / Switches (up to 4 per tab)
                                    ├─ Endpoints           (up to 4 per tab)
                                    ├─ Management         (2 host shells)
                                    └─ Troubleshooting    (2 host shells)
```

## Start here

Clone this project onto the **Linux host that runs Containerlab**. You can use
it entirely locally; no fork, template-generated repository or GitHub account is
needed to clone a public repository.

```sh
git clone https://github.com/booaad/clab-workspace.git
cd clab-workspace
```

If the repository is private, cloning requires access and GitHub authentication;
you still do not need to create a repository of your own.

Install the prerequisites in [setup](docs/setup.md), then install the tools and
launch the starter lab:

```sh
./install.sh
export PATH="$HOME/.local/bin:$PATH"

sudo containerlab deploy -t labs/starter/starter.clab.yml
clab-workspace starter
```

In the `h1` console, run `ping -c 3 192.0.2.2`. The starter uses two public Alpine
containers, not licensed network OS images. Deployment configures only those demo
nodes. Workspace creation opens consoles; it does not deploy/configure nodes.

Disconnect safely with Herdr's detach action. With our optional keybinding
example: Ctrl-B, release, q. Reconnect after SSH loss:

```sh
herdr --session network-labs
```

Sessions retain processes across SSH disconnects, not necessarily host reboots
or server restarts. See [operations](docs/operations.md).

## Make a new lab

From your repository root:

```sh
clab-new my-first-lab
# Edit labs/my-first-lab/my-first-lab.clab.yml and its README.
sudo containerlab deploy -t labs/my-first-lab/my-first-lab.clab.yml
clab-workspace my-first-lab
```

`clab-new` only creates files. It never deploys, pulls images, or changes an
existing lab. Names start with a lowercase letter and contain lowercase letters,
digits or hyphens, at most 32 characters. Existing destinations are refused.

Follow [creating labs](docs/creating-labs.md) for node/link edits, a third host,
vendor devices, naming, configuration persistence and sharing.

## Optional: keep your labs online

Only if you want your own online copy, use GitHub's **Use this template** or fork
this repository, then clone that copy instead. This is optional: installation,
lab creation and console work all function without creating an online repository.
A normal clone's `origin` points at this project, not a repository you own; do not
expect to push personal labs there. See [creating labs](docs/creating-labs.md#6-save-and-version-your-work)
for local versioning and optional sharing.

## Commands

| Command | Purpose |
| --- | --- |
| `clab-workspace --list` | Read deployed labs and nodes from Docker labels |
| `clab-workspace LAB_NAME` | Create or reuse that lab's console workspace |
| `clab-workspace --help` | Launcher usage |
| `clab-new LAB_NAME` | Create a lab under the current directory's `labs/` |
| `clab-new LAB_NAME --directory ~/labs` | Choose a different parent directory |
| `./install.sh` | User-local tools, templates, docs and completions |
| `./uninstall.sh` | Remove unchanged installed files, preserving edits/state |

## What's included

- `bin/`, `libexec/`: launcher, lab scaffolder and console adapter.
- `templates/linux/`: the source for newly generated two-host labs.
- `labs/starter/`: ready-to-deploy starter and exercise instructions.
- `examples/herdr/`: optional mouse, navigation and scrollback configuration.
- `completions/`: Bash and Zsh completion functions; activation is opt-in.
- `docs/`: [setup](docs/setup.md), [new labs](docs/creating-labs.md),
  [operations](docs/operations.md), [security](docs/security.md),
  [verification](docs/verification.md) and [upstream references](docs/references.md).
- `tests/`, `.github/workflows/`: offline checks; no privileged CI deployment.

## Compatibility and scope

Linux with Bash 4+, Docker access, `jq`, `flock`, and Herdr. Installation and
removal require Python 3; `clab-new` itself uses Bash and standard text/filesystem
utilities. Development tests require Python 3.11+ and PyYAML.
Containerlab is required to deploy labs, but discovery uses Docker metadata.
Run installation/workspaces as your ordinary user, not root. Use your existing
approved privilege mechanism for Containerlab deployment.

Baseline: Herdr 0.9.5, Containerlab 0.79.0, Docker 29.1.3. See
[verification](docs/verification.md) for what was actually tested; implemented
console adapters are not a promise of universal vendor-image compatibility.
Remote Docker contexts, Podman, macOS/Windows lab hosts and automatic workspace
reconciliation are outside the tested scope. Run tools on the actual lab host,
with the local Docker engine and readable topology files.

This is independent tooling, not an official Containerlab or Herdr project.
[MIT licensed](LICENSE); upstream software and container images have their own
licenses. No vendor images, credentials, private labs or captured traffic ship
with the template. See [contributing](CONTRIBUTING.md).
