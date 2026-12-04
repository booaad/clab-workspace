# __LAB_NAME__

Two Linux hosts joined by a dedicated data link:

    h1 (192.0.2.1/30) eth1 -------- eth1 h2 (192.0.2.2/30)

eth0 is Containerlab management; eth1 is the exercise link.

From the repository root, on your Linux lab host:

```sh
sudo containerlab deploy -t labs/__LAB_NAME__/__LAB_NAME__.clab.yml
clab-workspace __LAB_NAME__
```

In h1's console, run `ping -c 3 192.0.2.2`. In h2, try the reverse.
Inspect `ip address` and `ip route` to distinguish management from lab traffic.
No device credentials or vendor images are required. The Alpine image is pulled
from its public registry when missing; internet access may be required.

To remove only this lab (destructive to its running containers):

```sh
sudo containerlab destroy -t labs/__LAB_NAME__/__LAB_NAME__.clab.yml
```

This path assumes the default `labs/` parent. If you generated elsewhere, use
the actual topology path. A terminal workspace is independent of lab lifecycle;
close stale panes manually after teardown. Save wanted changes into this topology
before destroying containers: interactive changes are not persisted by Git.
