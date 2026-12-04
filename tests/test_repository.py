"""Repository consistency; no network, Docker or Herdr access."""
from pathlib import Path
import re
import tomllib
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]


class RepositoryTests(unittest.TestCase):
    def test_starter_matches_template(self):
        template = (ROOT / 'templates/linux/lab.clab.yml').read_text()
        self.assertEqual(template.replace('__LAB_NAME__', 'starter'),
                         (ROOT / 'labs/starter/starter.clab.yml').read_text())

    def test_topology_addresses_and_links(self):
        for path in [ROOT / 'templates/linux/lab.clab.yml', ROOT / 'labs/starter/starter.clab.yml']:
            data = yaml.safe_load(path.read_text().replace('__LAB_NAME__', 'test-lab'))
            self.assertEqual(set(data['topology']['nodes']), {'h1', 'h2'})
            self.assertEqual(data['topology']['defaults']['kind'], 'linux')
            self.assertEqual(data['topology']['links'], [{'endpoints': ['h1:eth1', 'h2:eth1']}])
            self.assertIn('192.0.2.1/30', str(data['topology']['nodes']['h1']['exec']))
            self.assertIn('192.0.2.2/30', str(data['topology']['nodes']['h2']['exec']))

    def test_markdown_relative_links_exist(self):
        for path in ROOT.rglob('*.md'):
            if '.git' in path.parts:
                continue
            for dest in re.findall(r'\[[^\]]+\]\(([^)]+)\)', path.read_text()):
                if '://' in dest or dest.startswith('#'):
                    continue
                target = dest.split('#')[0]
                self.assertTrue((path.parent / target).exists(), f'{path.relative_to(ROOT)} -> {dest}')

    def test_herdr_example_does_not_force_user_shell(self):
        config = tomllib.loads((ROOT / 'examples/herdr/config.toml').read_text())
        self.assertNotIn('default_shell', config['terminal'])
        self.assertEqual(config['keys']['prefix'], 'ctrl+b')
        self.assertEqual(config['advanced']['scrollback_limit_bytes'], 50000000)

    def test_ci_is_unprivileged_and_read_only(self):
        workflow = (ROOT / '.github/workflows/checks.yml').read_text()
        self.assertIn('contents: read', workflow)
        self.assertIn('persist-credentials: false', workflow)
        self.assertNotIn('self-hosted', workflow)
        self.assertNotIn('pull_request_target', workflow)
        self.assertNotIn('containerlab deploy', workflow)
        self.assertRegex(workflow, r'actions/checkout@[a-f0-9]{40}')


if __name__ == '__main__':
    unittest.main()
