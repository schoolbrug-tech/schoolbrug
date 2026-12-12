import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.test import SimpleTestCase
import install


class InstallerTests(SimpleTestCase):
    def test_prepare_generates_independent_secrets_and_never_overwrites_existing_config(self):
        with TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'.env.example').write_text('SCHOOLBRUG_HOST=\nDJANGO_SECRET_KEY=\nDB_PASSWORD=\nEMAIL_HOST=\n')
            host,created=install.configure(root,'ouders.schoolbrug.org')
            self.assertTrue(created)
            original=(root/'.env').read_bytes()
            self.assertEqual(install.configure(root,host),(host,False))
            self.assertEqual((root/'.env').read_bytes(),original)
            values=dict(line.split('=',1) for line in original.decode().splitlines())
            self.assertGreaterEqual(len(values['DJANGO_SECRET_KEY']),50)
            self.assertGreaterEqual(len(values['DB_PASSWORD']),48)
            self.assertNotEqual(values['DJANGO_SECRET_KEY'],values['DB_PASSWORD'])
            with self.assertRaises(RuntimeError):install.configure(root,'other.schoolbrug.org')
            self.assertEqual((root/'.env').read_bytes(),original)
            if os.name!='nt':self.assertEqual((root/'.env').stat().st_mode & 0o777,0o600)

    def test_check_is_read_only_and_does_not_create_config_or_start_containers(self):
        with patch.object(install,'prerequisites'),patch.object(install,'configure') as configure,patch.object(install,'run_docker') as docker:
            self.assertEqual(install.main(['--check']),0)
            configure.assert_not_called();docker.assert_not_called()

    def test_prepare_only_does_not_start_containers(self):
        with patch.object(install,'prerequisites'),patch.object(install,'configure',return_value=('ouders.schoolbrug.org',True)),patch.object(install,'run_docker') as docker:
            self.assertEqual(install.main(['--prepare-only','--host','ouders.schoolbrug.org']),0)
            docker.assert_not_called()

    def test_missing_docker_stops_without_writing(self):
        with patch('install.shutil.which',return_value=None),patch.object(install,'configure') as configure:
            self.assertEqual(install.main([]),1)
            configure.assert_not_called()

    def test_invalid_or_placeholder_hostnames_rejected(self):
        for value in ['https://schoolbrug.org','schoolbrug.org/path','schoolbrug.org:8443','127.0.0.1','localhost','school.example','-bad.schoolbrug.org','schoolbrug.org\nKEY=oops']:
            with self.subTest(value=value),self.assertRaises(ValueError):install.hostname(value)
