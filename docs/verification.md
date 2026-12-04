# Verification and limitations

## Exercised baseline

Packaging acceptance on December 3, 2026 used:

- Linux lab host, Herdr 0.9.5, Containerlab 0.79.0, Docker Engine 29.1.3.
- Alpine Linux image `alpine:3.21.3` for the starter topology.
- Python 3 unittest, PyYAML, Bash/Zsh syntax checks and ShellCheck 0.10.0.

These are tested versions, not a claim that they are the latest releases.

## Live starter acceptance

The included starter topology was copied under a unique temporary lab name,
then deployed on the existing lab host. Both directions of the data link returned
3/3 ICMP replies with zero loss. The Linux console helper opened an interactive
shell and executed a marker command. The disposable lab was destroyed afterward;
all seven pre-existing containers retained their IDs, start times, restart counts
and lifecycle states. The public Alpine image was pulled successfully.

This test used the unchanged imported console helper. It did not replace the
operator's installed scripts, modify existing lab topology or operate existing
Herdr workspaces. The image may remain cached after cleanup.

## Actual package acceptance

The complete package was also installed into a disposable HOME using the real
repository docs/templates, not replacement fixtures. An identical second install
preserved every managed file's mtime. Both source-tree and installed `clab-new`
generated valid rendered topologies; installed help found the bundled operations
guide. The installed uninstaller removed unchanged managed files while leaving
both newly authored labs intact. No live user's installed files were replaced.

## Automated checks

Run the current checks yourself rather than relying on a frozen test count:

```sh
python3 -m unittest discover -s tests -v
```

Coverage includes metadata discovery, empty/missing lab cases, unsafe names,
missing topology, workspace reuse without console injection, multi-tab grouping,
build records, console-command selection, installer/scaffolder safety and
repository consistency. Docker/Herdr/SSH command-boundary unit tests use explicit
fixtures: they are not live vendor-device or multiplexer tests.

The hosted `Checks` workflow runs offline tests, shell syntax and ShellCheck.
It does not deploy labs or connect to a personal host. Inspect the actual GitHub
run for the commit you use; workflow configuration alone is not proof of success.

## Prior operational provenance

The imported launcher was already in use for Cisco IOL labs, with workspace reuse
and SSH-disconnect persistence checked during its original setup. That operational
history is useful context, not a new packaging acceptance test of every Herdr
lifecycle path. No automated test in this repository proves reboot restoration.

## Not claimed

- No live Arista, Nokia, FRR/Quagga, traffic-generator or generic SSH vendor-image
  acceptance was performed during packaging.
- No macOS/Windows/Podman/remote-Docker support was exercised.
- No automatic adaptation to future Herdr API changes is promised.
- No whole-host bootstrap, host firewall isolation or hostile multi-tenant
  security boundary is supplied by the template.
- No vendor image redistribution or entitlement is included.

For a new environment, start with the included Linux lab, verify bidirectional
ping and real console access, then test one intended vendor image before scaling
up. The launcher intentionally does not reconcile edited/stale workspaces.
