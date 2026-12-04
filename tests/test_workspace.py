"""Offline boundary tests. Docker/Herdr/SSH executables are explicit fixtures."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

FIXTURE = r'''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
cmd=Path(sys.argv[0]).name
args=sys.argv[1:]
with open(os.environ['CALL_LOG'],'a') as f: f.write(json.dumps([cmd,*args])+'\n')
if cmd=='docker':
 if args[:2]==['ps','-aq']: print('a'*64 if os.environ.get('EMPTY')!='1' else '')
 elif args[0]=='inspect' and '--format' not in args: print(Path(os.environ['INVENTORY']).read_text())
 elif args[0]=='inspect': print('true' if '.State.Running' in args[2] else os.environ.get('SSH_ALIAS','clab-demo-h1'))
elif cmd=='herdr':
 if args[:2]==['--session','network-labs']: args=args[2:]
 if args==['workspace','list']:
  print(json.dumps({'result':{'workspaces':[{'label':'demo','workspace_id':'w9'}] if os.environ.get('REUSE')=='1' else []}}))
 elif args[:2]==['workspace','create']:
  print(json.dumps({'result':{'workspace':{'workspace_id':'w1'},'tab':{'tab_id':'w1:t1'},'root_pane':{'pane_id':'w1:p1'}}}))
 elif args[:2]==['tab','create']:
  n=len(Path(os.environ['CALL_LOG']).read_text().splitlines())
  print(json.dumps({'result':{'tab':{'tab_id':f'w1:t{n}'},'root_pane':{'pane_id':f'w1:p{n}'}}}))
 elif args[:2]==['pane','split']:
  n=len(Path(os.environ['CALL_LOG']).read_text().splitlines())
  print(json.dumps({'result':{'pane':{'pane_id':f'w1:p{n}'}}}))
'''


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        tools = self.home / 'tools'
        tools.mkdir()
        for name in ['docker', 'herdr', 'ssh']:
            p = tools / name
            p.write_text(FIXTURE)
            p.chmod(0o755)
        helper = self.home / '.local/libexec/clab-console'
        helper.parent.mkdir(parents=True)
        helper.write_text('#!/bin/sh\nexit 0\n')
        helper.chmod(0o755)
        self.topology = self.home / 'demo.clab.yml'
        self.topology.write_text('name: demo\n')
        self.inventory = self.home / 'inventory.json'
        self.log = self.home / 'calls.jsonl'
        self.env = dict(os.environ, HOME=str(self.home), PATH=f'{tools}:/usr/bin:/bin',
                        CALL_LOG=str(self.log), INVENTORY=str(self.inventory))
        for key in list(self.env):
            if key.startswith('HERDR_'):
                self.env.pop(key)
        self.set_nodes(['linux'])

    def set_nodes(self, kinds):
        self.inventory.write_text(json.dumps([
            {'Id': f'{i+1:064x}', 'Name': f'/clab-demo-n{i}',
             'Config': {'Image': 'alpine:3.21.3', 'Labels': {
                 'containerlab': 'demo', 'clab-node-name': f'n{i}',
                 'clab-node-kind': kind, 'clab-topo-file': str(self.topology)}},
             'State': {'Status': 'running'}, 'HostConfig': {'NetworkMode': 'clab'},
             'NetworkSettings': {'Networks': {'clab': {'IPAddress': f'172.20.20.{i+2}'}}}}
            for i, kind in enumerate(kinds)]))

    def run_script(self, *args, console=False, **env):
        return subprocess.run([str(ROOT / ('libexec/clab-console' if console else 'bin/clab-workspace')), *args],
                              env=dict(self.env, **env), text=True, capture_output=True)

    def calls(self):
        return [json.loads(x) for x in self.log.read_text().splitlines()] if self.log.exists() else []

    def test_help_requires_no_docker_or_herdr(self):
        p = self.run_script('--help', PATH='/usr/bin:/bin')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('--list', p.stdout)
        self.assertEqual(self.calls(), [])

    def test_list_reads_metadata_without_workspace_writes(self):
        p = self.run_script('--list')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('demo\tn0\tlinux\trunning\t172.20.20.2', p.stdout)
        self.assertTrue(all(c[0] == 'docker' for c in self.calls()))

    def test_empty_inventory(self):
        p = self.run_script('--list', EMPTY='1')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('No deployed', p.stdout)

    def test_unknown_lab_fails_before_herdr(self):
        p = self.run_script('missing')
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('not found', p.stderr)
        self.assertFalse(any(c[0] == 'herdr' for c in self.calls()))

    def test_missing_topology_fails_before_herdr(self):
        self.topology.unlink()
        p = self.run_script('demo')
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('Topology file', p.stderr)
        self.assertFalse(any(c[0] == 'herdr' for c in self.calls()))

    def test_unsafe_lab_name_is_not_executed(self):
        p = self.run_script('demo;touch INJECTED')
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(self.calls(), [])

    def test_unsafe_node_metadata_fails_before_herdr(self):
        nodes = json.loads(self.inventory.read_text())
        nodes[0]['Config']['Labels']['clab-node-name'] = 'x;touch INJECTED'
        self.inventory.write_text(json.dumps(nodes))
        p = self.run_script('demo')
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('Unsafe node', p.stderr)
        self.assertFalse(any(c[0] == 'herdr' for c in self.calls()))

    def test_existing_workspace_is_reused_without_console_injection(self):
        p = self.run_script('demo', REUSE='1')
        self.assertEqual(p.returncode, 0, p.stderr)
        calls = [c[3:] for c in self.calls() if c[0] == 'herdr']
        self.assertIn(['workspace', 'focus', 'w9'], calls)
        self.assertFalse(any('create' in c or 'run' in c for c in calls))

    def test_five_devices_create_additional_tab_and_record(self):
        self.set_nodes(['cisco_iol'] * 5 + ['linux'])
        p = self.run_script('demo')
        self.assertEqual(p.returncode, 0, p.stderr)
        calls = self.calls()
        runs = [c for c in calls if c[0] == 'herdr' and 'run' in c]
        self.assertEqual(len(runs), 6)
        self.assertTrue(any('Routers / Switches 2' in c for c in calls))
        record = json.loads((self.home / '.config/herdr/clab-workspaces/network-labs--demo.json').read_text())
        self.assertEqual(record['phase'], 'complete')
        self.assertEqual(len(record['nodes']), 6)
        self.assertFalse(any(c[0] == 'docker' and c[1] in ['start', 'stop', 'restart', 'exec', 'attach'] for c in calls))

    def test_linux_console_uses_docker_exec(self):
        p = self.run_script('a' * 64, 'linux', 'alpine:3.21.3', '172.20.20.2', console=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue(any(c[:4] == ['docker', 'exec', '-it', 'a' * 64] for c in self.calls()))

    def test_iol_console_disables_signal_proxy(self):
        p = self.run_script('a' * 64, 'cisco_iol', 'private-image', '', console=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue(any(c[:4] == ['docker', 'attach', '--sig-proxy=false', '--detach-keys'] for c in self.calls()))

    def test_fallback_ssh_preserves_alias_and_does_not_disable_host_checks(self):
        p = self.run_script('a' * 64, 'other_kind', 'image', '172.20.20.2', console=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        ssh = [c for c in self.calls() if c[0] == 'ssh'][0]
        self.assertEqual(ssh[-1], 'clab-demo-h1')
        self.assertIn('Hostname=172.20.20.2', ssh)
        self.assertFalse(any('StrictHostKeyChecking' in x for x in ssh))

    def test_unsafe_ssh_alias_is_rejected_before_connection(self):
        p = self.run_script('a' * 64, 'other_kind', 'image', '172.20.20.2',
                            console=True, SSH_ALIAS='-oProxyCommand=unsafe')
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('Unsafe Containerlab SSH alias', p.stderr)
        self.assertFalse(any(c[0] == 'ssh' for c in self.calls()))

    def test_packaged_help_points_to_bundled_operations_guide(self):
        p = self.run_script('--help')
        self.assertIn('~/.local/share/clab-workspace/docs/operations.md', p.stdout)


if __name__ == '__main__':
    unittest.main()
