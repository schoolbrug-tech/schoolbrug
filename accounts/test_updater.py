import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import subprocess
import shutil
from unittest import skipUnless
from unittest.mock import patch
from django.test import SimpleTestCase
import install
from deploy import updater


class ReleaseUpdateTests(SimpleTestCase):
    def setUp(self):
        # Temporary repositories must not inherit a developer's global hooks/templates.
        environment=patch.dict(os.environ, {'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':os.devnull,
                                           'GIT_TEMPLATE_DIR':'','GIT_CONFIG_COUNT':'0'})
        environment.start()
        self.addCleanup(environment.stop)

    def git(self, root, *args):
        result=subprocess.run(['git',*args],cwd=root,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if result.returncode:
            self.fail('Temporary Git command failed: '+result.stdout)
        return result.stdout.strip()

    def repositories(self, root):
        upstream=root/'upstream';upstream.mkdir()
        self.git(upstream,'init','-b','main')
        self.git(upstream,'config','user.name','SchoolBrug test')
        self.git(upstream,'config','user.email','test@example.org')
        (upstream/'version.txt').write_text('0.10')
        self.git(upstream,'add','.');self.git(upstream,'commit','-m','Initial test')
        self.git(upstream,'tag','v0.10')
        (upstream/'version.txt').write_text('0.15')
        self.git(upstream,'commit','-am','Update test')
        self.git(upstream,'tag','v0.15')
        checkout=root/'checkout'
        self.git(root,'clone','--branch','v0.10',str(upstream),str(checkout))
        return upstream,checkout

    @skipUnless(shutil.which('git'), 'Git CLI integration test requires Git on the test host.')
    def test_release_update_is_fast_forward_and_refuses_downgrade(self):
        with TemporaryDirectory() as folder:
            upstream,root=self.repositories(Path(folder))
            plan=updater.git_update_plan(root,{'tag_name':'v0.15','prerelease':True},repository=str(upstream))
            self.assertTrue(plan['changed'])
            updater.apply_git_update(root,plan)
            self.assertEqual((root/'version.txt').read_text(),'0.15')
            same=updater.git_update_plan(root,{'tag_name':'v0.15'},repository=str(upstream))
            self.assertFalse(same['changed'])
            with self.assertRaises(RuntimeError):updater.git_update_plan(root,{'tag_name':'v0.10'},repository=str(upstream))
            self.assertEqual((root/'version.txt').read_text(),'0.15')

    @skipUnless(shutil.which('git'), 'Git CLI integration test requires Git on the test host.')
    def test_source_edits_before_or_during_backup_are_not_overwritten(self):
        with TemporaryDirectory() as folder:
            upstream,root=self.repositories(Path(folder))
            plan=updater.git_update_plan(root,{'tag_name':'v0.15'},repository=str(upstream))
            (root/'version.txt').write_text('local correction')
            with self.assertRaises(RuntimeError):updater.apply_git_update(root,plan)
            with self.assertRaises(RuntimeError):updater.git_update_plan(root,{'tag_name':'v0.15'},repository=str(upstream))
            self.assertEqual((root/'version.txt').read_text(),'local correction')

    def test_missing_git_checkout_and_invalid_tag_refused(self):
        with TemporaryDirectory() as folder:
            root=Path(folder)
            with self.assertRaises(RuntimeError):updater.git_update_plan(root,{'tag_name':'v0.15'})
            (root/'.git').mkdir()
            with patch.object(updater,'run_git',return_value=''):
                with self.assertRaises(RuntimeError):updater.git_update_plan(root,{'tag_name':'--malicious'})

    def test_latest_release_uses_numeric_order_and_includes_published_pilot(self):
        releases=[{'tag_name':'v0.9','published_at':'2026-01-01'},
                  {'tag_name':'v0.15','published_at':'2026-12-12','prerelease':True},
                  {'tag_name':'v0.20','published_at':None,'draft':True},
                  {'tag_name':'v0.100','published_at':'2026-12-12','draft':True},
                  {'tag_name':'v0.14.9','published_at':'2026-12-01'}]
        from io import BytesIO
        with patch.object(updater,'urlopen',return_value=BytesIO(json.dumps(releases).encode())):
            self.assertEqual(updater.latest_release()['tag_name'],'v0.15')

    def example(self, folder):
        root=Path(folder)
        (root/'config').mkdir();(root/'config/version.py').write_text("VERSION = '0.15'\n")
        (root/'.env').write_text('DJANGO_SECRET_KEY=private-test\n')
        return root

    def test_current_healthy_installation_skips_and_ignores_school_data_in_hash(self):
        with TemporaryDirectory() as folder:
            root=self.example(folder)
            updater.save_state(root,[])
            status={'web':{'State':'running','Health':'healthy'},'db':{'State':'running','Health':'healthy'},'proxy':{'State':'running','Health':''}}
            self.assertTrue(updater.deployment_current(root,['web','db','proxy'],status))
            (root/'media').mkdir();(root/'media/private.pdf').write_bytes(b'private school data')
            self.assertTrue(updater.deployment_current(root,['web','db','proxy'],status))
            self.assertFalse(updater.deployment_current(root,['web','db','proxy'],status,force=True))
            (root/'.env').write_text('DJANGO_SECRET_KEY=new-test\n')
            self.assertFalse(updater.deployment_current(root,['web','db','proxy'],status))

    def test_changed_source_unhealthy_or_stopped_worker_requires_deployment(self):
        with TemporaryDirectory() as folder:
            root=self.example(folder);updater.save_state(root,['push-worker'])
            status={'web':{'State':'running','Health':'healthy'},'db':{'State':'running','Health':'healthy'},'push-worker':{'State':'exited'}}
            self.assertFalse(updater.deployment_current(root,['web','db'],status))
            status['push-worker']['State']='running'
            self.assertTrue(updater.deployment_current(root,['web','db'],status))
            status['web']['Health']='unhealthy'
            self.assertFalse(updater.deployment_current(root,['web','db'],status))
            status['web']['Health']='healthy'
            (root/'config/version.py').write_text("VERSION = '0.16'\n")
            self.assertFalse(updater.deployment_current(root,['web','db'],status))

    def test_compose_json_array_and_json_lines_are_supported(self):
        data=[{'Service':'web','State':'running','Health':'healthy'},{'Service':'db','State':'running','Health':'healthy'}]
        for raw in [json.dumps(data),'\n'.join(json.dumps(row) for row in data)]:
            status=updater.container_status(lambda *a,**kw:SimpleNamespace(stdout=raw))
            self.assertEqual(set(status),{'web','db'})

    def test_backup_failure_prevents_source_update(self):
        with TemporaryDirectory() as folder:
            root=self.example(folder)
            args=SimpleNamespace(local=True,host=None,backup_dir=None,refresh_images=False)
            docker=lambda *a,**kw:SimpleNamespace(stdout='web\ndb\n')
            with patch.object(install,'ROOT',root),patch.object(install,'configure',return_value=('parents.schoolbrug.org',False)),\
                 patch.object(install,'run_docker',side_effect=docker),patch.object(install,'container_status',return_value={'db':{'State':'running'}}),\
                 patch.object(install,'backup_before_update',side_effect=RuntimeError('Backup failed')),patch.object(install,'save_state') as save:
                with self.assertRaises(RuntimeError):install.deploy(args)
                save.assert_not_called()

    def test_lock_blocks_parallel_installer_and_is_released_after_failure(self):
        with TemporaryDirectory() as folder:
            root=Path(folder)
            with self.assertRaises(ValueError):
                with install.update_lock(root):
                    with self.assertRaises(RuntimeError):
                        with install.update_lock(root):pass
                    raise ValueError('test error')
            self.assertFalse((root/'.schoolbrug-update.lock').exists())

    def test_installed_tools_are_not_reinstalled(self):
        with patch('deploy.updater.shutil.which',return_value='present'),patch('deploy.updater.subprocess.run',return_value=SimpleNamespace(returncode=0)) as run:
            updater.install_missing_tools(yes=True)
            self.assertEqual(run.call_count,1)
            self.assertEqual(run.call_args.args[0],['docker','compose','version'])
