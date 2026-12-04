# Security and sharing

- Run only on a trusted lab host. Docker access is effectively root-equivalent.
  The installer never grants it or changes socket permissions.
- Review topology as executable infrastructure: mounts, exec hooks, network mode
  and privileges can affect the host. A public image is not automatically safe.
- The scaffolder creates files; the launcher opens consoles. Only your explicit
  Containerlab lifecycle commands deploy or destroy nodes.
- Device metadata is not intentionally evaluated as shell code. Lab/node names
  and container IDs are checked before creating console commands. Use trusted
  Docker metadata: arbitrary third-party containers are not a security boundary.
- SSH keeps your host-key/authentication policy. Never publish keys or use
  blanket host-key-check disabling to make onboarding easier.
- Keep vendor image binaries, license files and entitlement material outside
  Git. Obtain images under the vendor's own license. Project MIT licensing does
  not grant rights to Docker, Containerlab, Herdr or third-party images.
- Do not commit raw workspace state, logs, captures or generated device directories.
  Review staged files even if `.gitignore` appears comprehensive.
- Treat a template-generated repository as your own history. Making it public
  later also exposes earlier commits: inspect the full history first. Removing
  a leaked credential from the current tree is not remediation; rotate it.
- CI is offline and unprivileged with read-only repository permissions. Pull
  requests do not receive host SSH keys, Docker credentials or deployment rights.

Report a vulnerability privately through GitHub's available private reporting
features or the owner's established private contact; do not post exploit details
or secrets in a public issue. Private reporting availability depends on repository
settings. No security response SLA is promised by this starter project.
