"""Packaging integration tests: only private HOME and source fixtures are used."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PackagingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.source = self.base / 'source'
        self.source.mkdir()
        for name in ('install.sh', 'uninstall.sh', 'bin', 'libexec', 'completions'):
            src = ROOT / name
            if src.is_dir():
                shutil.copytree(src, self.source / name)
            elif src.exists():
                shutil.copy2(src, self.source / name)
        self.home = self.base / 'home'
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home))
        self.template = self.source / 'templates/linux'
        self.template.mkdir(parents=True)
        (self.template / 'lab.clab.yml').write_text('name: __LAB_NAME__\ntopology: {}\n')
        (self.template / 'README.md').write_text('# __LAB_NAME__\n')
        (self.source / 'README.md').write_text('fixture docs\n')
        (self.source / 'docs').mkdir()
        (self.source / 'docs/guide.md').write_text('guide\n')

    def run_script(self, path, *args, cwd=None):
        return subprocess.run(['bash', str(path), *args], cwd=cwd or self.base,
                              env=self.env, text=True, capture_output=True)

    def test_source_scaffold(self):
        result = self.run_script(self.source / 'bin/clab-new', 'demo')
        self.assertEqual(result.returncode, 0, result.stderr)
        dest = self.base / 'labs/demo'
        self.assertEqual((dest / 'demo.clab.yml').read_text(), 'name: demo\ntopology: {}\n')
        self.assertEqual((dest / 'README.md').read_text(), '# demo\n')

    def test_scaffold_options_validation_and_existing_destination(self):
        script = self.source / 'bin/clab-new'
        for args in ((), ('../escape',), ('UPPER',), ('a/b',), ('a' * 33,),
                     ('--wat',), ('ok', 'extra'), ('--directory',), ('-bad',), ('a;touch nope',)):
            with self.subTest(args=args):
                self.assertNotEqual(self.run_script(script, *args).returncode, 0)
        help_result = self.run_script(script, '--help')
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn('--directory', help_result.stdout)
        parent = self.base / 'custom parent'
        result = self.run_script(script, '--directory', str(parent), 'a-1')
        self.assertEqual(result.returncode, 0, result.stderr)
        readme = parent / 'a-1/README.md'
        readme.write_text('keep')
        self.assertNotEqual(self.run_script(script, 'a-1', '--directory', str(parent)).returncode, 0)
        self.assertEqual(readme.read_text(), 'keep')

    def test_install_allowlist_idempotency_and_no_dotfile_changes(self):
        for name in ('.bashrc', '.zshrc'):
            (self.home / name).write_text('unchanged\n')
        (self.source / 'state').mkdir()
        (self.source / 'state/secret').write_text('never copy')
        (self.source / 'docs/.git').mkdir()
        (self.source / 'docs/.git/config').write_text('never copy')
        script = self.source / 'install.sh'
        result = self.run_script(script)
        self.assertEqual(result.returncode, 0, result.stderr)
        prefix = self.home / '.local'
        for rel in ('bin/clab-workspace', 'bin/clab-new', 'libexec/clab-console',
                    'share/clab-workspace/README.md', 'share/clab-workspace/docs/guide.md',
                    'share/clab-workspace/templates/linux/lab.clab.yml',
                    'share/zsh/site-functions/_clab-workspace'):
            self.assertTrue((prefix / rel).is_file(), rel)
        self.assertTrue(os.access(prefix / 'bin/clab-new', os.X_OK))
        before = {str(p.relative_to(prefix)): p.read_bytes() for p in prefix.rglob('*') if p.is_file()}
        result = self.run_script(script)
        self.assertEqual(result.returncode, 0, result.stderr)
        after = {str(p.relative_to(prefix)): p.read_bytes() for p in prefix.rglob('*') if p.is_file()}
        self.assertEqual(before, after)
        self.assertFalse(any('secret' in p or '.git/' in p for p in after))
        self.assertFalse((self.home / '.config/herdr').exists())
        for name in ('.bashrc', '.zshrc'):
            self.assertEqual((self.home / name).read_text(), 'unchanged\n')

    def test_conflict_refused_and_force_makes_unique_backups(self):
        target = self.home / '.local/bin/clab-new'
        target.parent.mkdir(parents=True)
        target.write_text('first original')
        script = self.source / 'install.sh'
        result = self.run_script(script)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(target.read_text(), 'first original')
        self.assertFalse((target.parent / 'clab-workspace').exists())
        result = self.run_script(script, '--force')
        self.assertEqual(result.returncode, 0, result.stderr)
        backups = self.home / '.local/share/clab-workspace/backups'
        copies = list(backups.rglob('clab-new'))
        self.assertEqual([p.read_text() for p in copies], ['first original'])
        target.write_text('second original')
        result = self.run_script(script, '--force')
        self.assertEqual(result.returncode, 0, result.stderr)
        copies = list(backups.rglob('clab-new'))
        self.assertEqual(sorted(p.read_text() for p in copies), ['first original', 'second original'])

    def test_installer_rejects_symlink_targets_parents_and_source(self):
        outside = self.base / 'outside'
        outside.mkdir()
        original = outside / 'clab-new'
        original.write_text('keep outside')
        prefix = self.home / '.local'
        prefix.mkdir()
        (prefix / 'bin').symlink_to(outside, target_is_directory=True)
        result = self.run_script(self.source / 'install.sh', '--force')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(original.read_text(), 'keep outside')
        self.assertEqual(list(outside.iterdir()), [original])
        (prefix / 'bin').unlink()
        (prefix / 'bin').mkdir()
        (prefix / 'bin/clab-new').symlink_to(original)
        self.assertNotEqual(self.run_script(self.source / 'install.sh', '--force').returncode, 0)
        self.assertEqual(original.read_text(), 'keep outside')
        (prefix / 'bin/clab-new').unlink()
        (self.source / 'docs/leak').symlink_to(original)
        self.assertNotEqual(self.run_script(self.source / 'install.sh').returncode, 0)
        self.assertFalse((prefix / 'share/clab-workspace/docs/leak').exists())

    def test_uninstall_preserves_modified_files_state_labs_and_backups(self):
        installed = self.run_script(self.source / 'install.sh')
        self.assertEqual(installed.returncode, 0, installed.stderr)
        prefix = self.home / '.local'
        changed = prefix / 'bin/clab-workspace'
        changed.write_text('user modified\n')
        preserved = [self.home / '.config/herdr/clab-workspaces/state.json',
                     self.home / 'labs/demo/demo.clab.yml',
                     prefix / 'share/clab-workspace/backups/manual/clab-new',
                     prefix / 'share/clab-workspace/unmanaged.txt']
        for path in preserved:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('keep\n')
        script = self.source / 'uninstall.sh'
        result = self.run_script(script)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(changed.read_text(), 'user modified\n')
        for path in preserved:
            self.assertEqual(path.read_text(), 'keep\n')
        self.assertFalse((prefix / 'bin/clab-new').exists())
        self.assertFalse((prefix / 'libexec/clab-console').exists())
        self.assertEqual(self.run_script(script).returncode, 0)

    def test_installed_scaffold_works_without_source_or_docker(self):
        guards = self.base / 'guards'
        guards.mkdir()
        marker = self.base / 'forbidden-command'
        for name in ('docker', 'herdr', 'containerlab', 'curl', 'wget'):
            command = guards / name
            command.write_text('#!/bin/bash\nprintf called > "$FORBIDDEN_MARKER"\nexit 99\n')
            command.chmod(0o755)
        self.env.update(PATH=str(guards) + ':' + self.env['PATH'], FORBIDDEN_MARKER=str(marker))
        installed = self.run_script(self.source / 'install.sh')
        self.assertEqual(installed.returncode, 0, installed.stderr)
        shutil.rmtree(self.source)
        result = self.run_script(self.home / '.local/bin/clab-new', 'installed-lab')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.base / 'labs/installed-lab/README.md').read_text(), '# installed-lab\n')
        self.assertFalse(marker.exists(), 'install/scaffold called an external deployment/network command')

    def test_uninstaller_refuses_unsafe_manifest_paths(self):
        import hashlib
        import json
        outside = self.home / 'precious'
        outside.write_text('keep')
        state = self.home / '.local/share/clab-workspace/install-manifest.json'
        state.parent.mkdir(parents=True)
        for rel in ('../precious', str(outside), 'share/clab-workspace/backups/keep',
                    'share/clab-workspace/docs/../../../../precious'):
            with self.subTest(rel=rel):
                state.write_text(json.dumps({rel: hashlib.sha256(b'keep').hexdigest()}))
                result = self.run_script(self.source / 'uninstall.sh')
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(outside.read_text(), 'keep')

    def test_uninstaller_preserves_symlink_replacements(self):
        result = self.run_script(self.source / 'install.sh')
        self.assertEqual(result.returncode, 0, result.stderr)
        target = self.home / '.local/bin/clab-new'
        outside = self.base / 'saved'
        outside.write_bytes(target.read_bytes())
        target.unlink()
        target.symlink_to(outside)
        result = self.run_script(self.source / 'uninstall.sh')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(target.is_symlink())
        self.assertTrue(outside.is_file())

    def test_bash_completion_reads_only_docker_labels(self):
        fakebin = self.base / 'fakebin'
        fakebin.mkdir()
        docker = fakebin / 'docker'
        log = self.base / 'docker-args'
        docker.write_text('#!/bin/bash\nprintf "%s\\n" "$@" > "$DOCKER_LOG"\nprintf "%s\\n" demo demo z-last "unsafe name" "bad;command"\n')
        docker.chmod(0o755)
        env = dict(self.env, PATH=str(fakebin) + ':' + self.env['PATH'], DOCKER_LOG=str(log))
        completion = self.source / 'completions/bash/clab-workspace'
        result = subprocess.run(['bash', '-c', 'source "$1"; COMP_WORDS=(clab-workspace ""); COMP_CWORD=1; _clab_workspace; printf "%s\\n" "${COMPREPLY[@]}"', 'bash', str(completion)],
                                env=env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), ['--list', '--help', '-h', 'demo', 'z-last'])
        self.assertEqual(log.read_text().splitlines(), ['ps', '-a', '--filter', 'label=containerlab', '--format', '{{.Label "containerlab"}}'])

    def test_completion_and_uninstaller_are_installed(self):
        result = self.run_script(self.source / 'install.sh')
        self.assertEqual(result.returncode, 0, result.stderr)
        prefix = self.home / '.local'
        self.assertTrue((prefix / 'share/bash-completion/completions/clab-workspace').is_file())
        self.assertEqual((prefix / 'share/bash-completion/completions/clab-workspace').read_bytes(),
                         (self.source / 'completions/bash/clab-workspace').read_bytes())
        self.assertEqual((prefix / 'share/zsh/site-functions/_clab-new').read_bytes(),
                         (self.source / 'completions/zsh/_clab-new').read_bytes())
        uninstall = prefix / 'bin/clab-workspace-uninstall'
        self.assertTrue(os.access(uninstall, os.X_OK))
        self.assertEqual(self.run_script(uninstall).returncode, 0)
        self.assertFalse(uninstall.exists())

    @unittest.skipUnless(shutil.which('zsh'), 'zsh is not available')
    def test_zsh_new_completion_flags(self):
        completion = self.source / 'completions/zsh/_clab-new'
        result = subprocess.run(['zsh', '-f', '-c', '_arguments() { print -l -- "$@"; }; source "$1"', 'zsh', str(completion)],
                                env=self.env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--directory', result.stdout)
        self.assertIn('--help', result.stdout)
        self.assertIn('_directories', result.stdout)

    def test_existing_different_manifest_is_not_silently_overwritten(self):
        state = self.home / '.local/share/clab-workspace/install-manifest.json'
        state.parent.mkdir(parents=True)
        state.write_text('unrelated existing metadata')
        result = self.run_script(self.source / 'install.sh')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(state.read_text(), 'unrelated existing metadata')
        result = self.run_script(self.source / 'install.sh', '--force')
        self.assertEqual(result.returncode, 0, result.stderr)
        backups = list((state.parent / 'backups').rglob('install-manifest.json'))
        self.assertEqual([p.read_text() for p in backups], ['unrelated existing metadata'])

    def test_force_replacement_does_not_mutate_hardlinked_original(self):
        outside = self.base / 'original'
        outside.write_text('keep original inode')
        target = self.home / '.local/bin/clab-new'
        target.parent.mkdir(parents=True)
        os.link(outside, target)
        result = self.run_script(self.source / 'install.sh', '--force')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(outside.read_text(), 'keep original inode')
        self.assertNotEqual(target.stat().st_ino, outside.stat().st_ino)

    def test_installed_scaffold_ignores_unrelated_prefix_templates(self):
        installed = self.run_script(self.source / 'install.sh')
        self.assertEqual(installed.returncode, 0, installed.stderr)
        shadow = self.home / '.local/templates/linux'
        shadow.mkdir(parents=True)
        (shadow / 'README.md').write_text('wrong template')
        (shadow / 'shadow.clab.yml').write_text('wrong topology')
        result = self.run_script(self.home / '.local/bin/clab-new', 'demo')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.base / 'labs/demo/README.md').read_text(), '# demo\n')

    def test_partial_uninstall_does_not_mutate_hardlinked_manifest(self):
        installed = self.run_script(self.source / 'install.sh')
        self.assertEqual(installed.returncode, 0, installed.stderr)
        state = self.home / '.local/share/clab-workspace/install-manifest.json'
        outside = self.base / 'saved-manifest'
        os.link(state, outside)
        before = outside.read_bytes()
        (self.home / '.local/bin/clab-new').write_text('changed')
        result = self.run_script(self.source / 'uninstall.sh')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(outside.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
