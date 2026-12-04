# Create and share a lab

## 1. Scaffold

From the root of your local clone. No online repository is needed:

```sh
clab-new ospf-practice
```

This produces `labs/ospf-practice/ospf-practice.clab.yml` and a README. The initial
lab is two Alpine Linux hosts with one data link; it does not pretend to contain
an OSPF router. Choose a meaningful name, then edit the topology for the intended
exercise. Use `--directory ~/labs` if you want another parent; commands printed
in a generated README assume the default relative `labs/` path.

Use a unique deployed name on a shared host. The generated `name:` becomes both
the Containerlab lab identity and Herdr workspace label. Directory names are for
your organization; changing only a directory name does not rename deployed nodes.
Do not rename a deployed lab and then assume the new file will destroy the old one.

## 2. Understand the starter

```text
h1 eth1 (192.0.2.1/30) -------- (192.0.2.2/30) eth1 h2
```

`topology.defaults` sets Linux kind, a pinned Alpine tag and a long-running command.
`nodes` declares devices. `links` joins named interfaces. Per-node `exec` commands
configure only this demo's eth1 data addresses at deployment. eth0 is management;
do not repurpose it for exercise links. No host ports are published.

Topology exec hooks execute real commands. Review any downloaded topology as code
before deployment, especially mounts, host networking, capabilities and exec hooks.

## 3. Add a third host

For a simple second segment, edit the generated YAML:

- Add `h3` under `nodes`, with exec commands assigning `192.0.2.6/30` to `eth1`
  and bringing that interface up.
- Add `ip address add 192.0.2.5/30 dev eth2` and `ip link set eth2 up` to h2's exec.
- Add a link with endpoints `h2:eth2` and `h3:eth1`.

h2 can ping h3 at 192.0.2.6. h1 cannot automatically reach that second segment:
routing and forwarding are a separate exercise. Update the diagram and verification
commands in your lab README. Edit before first deployment, or save state and follow
your installed Containerlab version's lifecycle procedure. Do not assume live
reconciliation behavior is identical across Containerlab releases.

## 4. Deploy and verify

```sh
sudo containerlab deploy -t labs/ospf-practice/ospf-practice.clab.yml
clab-workspace --list
clab-workspace ospf-practice
```

The discovery output's LAB column is the name to pass to `clab-workspace`.
In h1's console run `ping -c 3 192.0.2.2`; inspect IP addresses/routes if it fails.
A running container is not proof of correct data-plane configuration.

## 5. Use network operating systems

Choose kind/image/interface naming from the vendor's current Containerlab kind
documentation. Do not change only the image while retaining Linux-specific startup
commands. See the [adapter table](operations.md) for how consoles are selected.

For a Cisco IOL lab, for example, use the documented `cisco_iol` kind and an image
you have legally obtained/built. Keep binaries and license material outside Git.
For startup configuration, use that kind's documented configuration mechanism and
commit only sanitized authored configuration. Supply user/keys for SSH fallback
through your own SSH config; this project does not embed login credentials.

The automatic tab category comes from kind/image, not names: a router called
`src` still goes into the router tabs. FRR/Quagga Linux images use vtysh by adapter
convention; arbitrary custom images may require a different console command.

## 6. Save and version your work

Interactive changes inside containers are not automatically written to topology
files or Git. Put intended configuration in supported startup files/exec hooks,
then test rebuilding that specific disposable lab before calling it reproducible.
Some vendor state may persist in generated directories: export/sanitize the intended
configuration deliberately rather than committing a runtime directory wholesale.

You can keep the files entirely locally. Git commits are optional but useful
for tracking changes; they do not require an online repository.

If you choose to version a lab in your local clone:

```sh
git status --short
git diff
git add labs/ospf-practice
git diff --cached --stat
git diff --cached
# After reviewing all staged files:
git commit -m "lab: add ospf practice topology"
```

Only if you want online sharing or backup, create your own repository using
GitHub's template/fork option and work in its clone, or configure a separate remote
you own. Run `git remote -v` and verify the destination before pushing. The default
`origin` of a direct clone points at this upstream project; pushing personal labs
there is not part of the workflow. None of these online steps are needed to run labs.

Include prerequisites/image source, diagram, objectives, deploy/destroy commands,
expected verification, and reset/persistence behavior in each README. Explain
licenses without redistributing images. For troubleshooting exercises, keep the
student brief separate from optional solutions so the fault isn't spoiled.

`.gitignore` excludes common generated artifacts but is not a secret scanner.
Never force-add device keys, tokens, passwords, images, captures or raw session logs.

## 7. Tear down only the intended lab

Save wanted configuration first. This removes its running containers:

```sh
sudo containerlab destroy -t labs/ospf-practice/ospf-practice.clab.yml
```

Avoid `--all`. `--cleanup` additionally deletes generated lab artifacts, so it is
not part of the default instructions. Deleting containers does not close Herdr
workspaces; detach/logout and close their stale panes separately. To roll back
an authored topology, make a normal Git revert, review it and explicitly redeploy
the intended lab. A Git revert alone never restores running device state.
