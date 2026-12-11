import os
from pathlib import Path
import tempfile
import unittest

SOURCE=Path(__file__).resolve().parents[1]/'install-7070-replace-v1.sh'
CODE=SOURCE.read_text().split("<<'IMAGE_ARCHIVE_CLEANUP'\n",1)[1].split('\nIMAGE_ARCHIVE_CLEANUP',1)[0]

class CleanupTests(unittest.TestCase):
    def test_removes_only_managed_images_and_updates_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);project=root/'project';backups=project/'backups';backups.mkdir(parents=True)
            session=backups/'session-20261113-222219-26421';session.mkdir()
            (session/'api-image.tar').write_bytes(b'image')
            (session/'postgres.dump').write_bytes(b'database')
            manifest='a'*64+'  api-image.tar\n'+'b'*64+'  postgres.dump\n'
            (session/'SHA256SUMS').write_text(manifest)
            other=backups/'unmanaged';other.mkdir();(other/'api-image.tar').write_bytes(b'keep')
            code=CODE.replace("Path('/run/lock/vpscloud-evolution-session.lock')",repr(str(root/'lock')))
            # Keep lock operations on Path while using an isolated test directory.
            code=code.replace("lock="+repr(str(root/'lock')),"lock=Path("+repr(str(root/'lock'))+")")
            from unittest.mock import patch
            with patch.dict(os.environ,{'EVOLUTION_CLEANUP_PROJECT':str(project),'EVOLUTION_CLEANUP_VERIFIED':'1','EVOLUTION_SESSION_HELPER':str(SOURCE.parent/'evolution-reinstall.py')}):
                exec(compile(code,'cleanup','exec'),{})
                exec(compile(code,'cleanup','exec'),{})
            self.assertFalse((session/'api-image.tar').exists())
            self.assertEqual((session/'postgres.dump').read_bytes(),b'database')
            self.assertEqual((session/'SHA256SUMS').read_text(),'b'*64+'  postgres.dump\n')
            self.assertEqual((session/'SHA256SUMS.before-image-cleanup').read_text(),manifest)
            self.assertTrue((other/'api-image.tar').exists())

    @unittest.skipIf(os.name=='nt','POSIX flock regression')
    def test_idle_file_is_migrated_but_live_file_and_directory_are_respected(self):
        import fcntl,runpy
        session_lock=runpy.run_path(str(SOURCE.parent/'evolution-reinstall.py'))['session_lock']
        with tempfile.TemporaryDirectory() as tmp:
            lock=Path(tmp)/'lock';lock.touch()
            with lock.open('r+') as active:
                fcntl.flock(active,fcntl.LOCK_EX|fcntl.LOCK_NB)
                with self.assertRaisesRegex(ValueError,'realmente'): 
                    with session_lock(lock):self.fail('Cannot enter a busy lock')
                self.assertTrue(lock.is_file())
            with session_lock(lock):
                self.assertTrue(lock.is_dir())
                with self.assertRaises(ValueError):
                    with session_lock(lock):self.fail('Cannot enter held directory')
            self.assertFalse(lock.exists())
            with session_lock(lock):self.assertTrue(lock.is_dir())
            self.assertFalse(lock.exists())

    def test_retry_succeeds_after_busy_directory_is_released(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);project=base/'project';folder=project/'backups/session-20261211-060000-100';folder.mkdir(parents=True)
            image=folder/'api-image.tar';image.write_bytes(b'archive');lock=base/'lock';lock.mkdir()
            code=CODE.replace("Path('/run/lock/vpscloud-evolution-session.lock')",'Path('+repr(str(lock))+')')
            env={'EVOLUTION_CLEANUP_PROJECT':str(project),'EVOLUTION_CLEANUP_VERIFIED':'1','EVOLUTION_SESSION_HELPER':str(SOURCE.parent/'evolution-reinstall.py')}
            with patch.dict(os.environ,env):
                with self.assertRaises(SystemExit):exec(compile(code,'cleanup','exec'),{})
                self.assertTrue(image.exists());lock.rmdir()
                exec(compile(code,'cleanup','exec'),{})
                self.assertFalse(image.exists())

    def test_periodic_cleanup_waits_for_healthy_api_without_deleting_archives(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);project=base/'project';folder=project/'backups/session-20261211-060000-100';folder.mkdir(parents=True)
            image=folder/'api-image.tar';image.write_bytes(b'archive');lock=base/'lock'
            code=CODE.replace("Path('/run/lock/vpscloud-evolution-session.lock')",'Path('+repr(str(lock))+')')
            env={'EVOLUTION_CLEANUP_PROJECT':str(project),'EVOLUTION_CLEANUP_VERIFIED':'0','EVOLUTION_SESSION_HELPER':str(SOURCE.parent/'evolution-reinstall.py')}
            with patch.dict(os.environ,env),patch('subprocess.check_output',side_effect=RuntimeError('not ready')):
                with self.assertRaises(SystemExit):exec(compile(code,'cleanup','exec'),{})
            self.assertTrue(image.exists());self.assertFalse(lock.exists())

if __name__=='__main__':unittest.main()
