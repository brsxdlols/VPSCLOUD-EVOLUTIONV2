import importlib.util,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock
try:
 spec=importlib.util.spec_from_file_location('web_update',Path(__file__).resolve().parents[1]/'evolution-web-update.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
except ImportError:w=None
@unittest.skipIf(w is None,'POSIX worker')
class WebUpdateTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  for name,value in [('ROOT',self.root),('QUEUE',self.root/'requests')]:
   p=patch.object(w,name,value);p.start();self.addCleanup(p.stop)
  p=patch.object(w.os,'chown');p.start();self.addCleanup(p.stop)
  w.QUEUE.mkdir()
 def put(self,name,value):w.atomic(self.root/name,value)
 def value(self,action='check',sha='a'*40):return {'id':'b'*32,'action':action,'actor':'native-user','created_at':int(w.time.time()),'sha':sha}
 def test_check_never_runs_installer_and_compares_installer_hash(self):
  self.put('installed.json',{'installer_sha256':'same'})
  with patch.object(w,'api_version',return_value='2.3.8'),patch.object(w,'latest',return_value=({'sha':'a'*40,'installer_sha256':'same'},b'installer')),patch.object(w,'execute_installer') as execute:
   w.process(self.value());execute.assert_not_called()
  self.assertEqual(w.read(self.root/'status.json')['phase'],'current');self.assertEqual(w.read(self.root/'status.json')['api_version'],'2.3.8');self.assertIn('Nenhuma atualizacao',w.read(self.root/'status.json')['message'])
 def test_progress_uses_only_known_stages_and_refreshes_heartbeat(self):
  folder=self.root/'job-fixture';folder.mkdir()
  (folder/'installer.log').write_text('private secret\nVPSCLOUD_PROGRESS:backup\nVPSCLOUD_PROGRESS:not_allowed\n')
  self.put('status.json',{'phase':'updating','request_id':'b'*32,'stage':'prepare','started_at':1})
  with patch.object(w.time,'time',return_value=100):w.publish_progress(folder)
  state=w.read(self.root/'status.json');self.assertEqual(state['stage'],'backup');self.assertEqual(state['heartbeat_at'],100);self.assertEqual(state['stage_updated_at'],100);self.assertNotIn('secret',json.dumps(state))
  with patch.object(w.time,'time',return_value=110):w.publish_progress(folder)
  state=w.read(self.root/'status.json');self.assertEqual(state['heartbeat_at'],110);self.assertEqual(state['stage_updated_at'],100)
 def test_waiting_installer_keeps_reporting_progress(self):
  child=Mock();child.wait.side_effect=[w.subprocess.TimeoutExpired('sh',5),0]
  with patch.object(w.subprocess,'check_output',return_value=b'2.3.8\n'),patch.object(w.subprocess,'Popen',return_value=child),patch.object(w,'publish_progress') as progress:
   w.execute_installer(b'#!/bin/sh\nexit 0\n','a'*40)
  self.assertEqual(child.wait.call_count,2);self.assertGreaterEqual(progress.call_count,3)
 def test_api_upgrade_is_available_even_when_installer_hash_matches(self):
  self.put('installed.json',{'installer_sha256':'same'})
  with patch.object(w,'api_version',return_value='2.3.7'),patch.object(w,'latest',return_value=({'sha':'a'*40,'installer_sha256':'same','api_version':'2.3.8'},b'installer')):
   w.process(self.value())
  state=w.read(self.root/'status.json');self.assertEqual(state['phase'],'available');self.assertTrue(state['api_upgrade']);self.assertEqual(state['target_api_version'],'2.3.8')
 def test_results_remain_available_after_another_request_finishes(self):
  first={'request_id':'b'*32,'phase':'current','message':'done'}
  self.put('status.json',first)
  self.put('status.json',{'request_id':'c'*32,'phase':'checking'})
  self.assertEqual(w.read(self.root/'results'/('b'*32+'.json')),first)
 def test_rejects_unapproved_release_before_download_or_execution(self):
  self.put('status.json',{'phase':'available','latest_sha':'c'*40,'latest_installer_sha256':'hash'})
  with patch.object(w,'remote') as remote,patch.object(w,'execute_installer') as execute:
   with self.assertRaises(ValueError):w.process(self.value('update'))
   remote.assert_not_called();execute.assert_not_called()
 def test_only_root_checked_content_can_be_installed(self):
  source=b'#!/bin/sh\nexit 0\n';sha='a'*40
  self.put('status.json',{'phase':'available','latest_sha':sha,'latest_installer_sha256':w.hashlib.sha256(source).hexdigest()})
  with patch.object(w,'remote',return_value=source) as remote,patch.object(w,'execute_installer') as execute:
   w.process(self.value('update'));remote.assert_called_once_with(w.RAW+'/'+sha+'/'+w.SCRIPT);execute.assert_called_once_with(source,sha)
  self.assertEqual(w.read(self.root/'installed.json')['sha'],sha);self.assertEqual(w.read(self.root/'status.json')['phase'],'success')
 def test_tampered_download_is_never_executed(self):
  self.put('status.json',{'phase':'available','latest_sha':'a'*40,'latest_installer_sha256':'d'*64})
  with patch.object(w,'remote',return_value=b'changed'),patch.object(w,'execute_installer') as execute:
   with self.assertRaises(ValueError):w.process(self.value('update'))
   execute.assert_not_called()
 def test_failed_install_does_not_advance_installed_version(self):
  source=b'#!/bin/sh\nexit 1\n';self.put('installed.json',{'sha':'old'})
  self.put('status.json',{'phase':'available','latest_sha':'a'*40,'latest_installer_sha256':w.hashlib.sha256(source).hexdigest()})
  with patch.object(w,'remote',return_value=source),patch.object(w,'execute_installer',side_effect=ValueError('failed')):
   with self.assertRaises(ValueError):w.process(self.value('update'))
  self.assertEqual(w.read(self.root/'installed.json')['sha'],'old')
 def test_command_url_fields_and_symlinks_are_rejected(self):
  file=w.QUEUE/('b'*32+'.json');value=self.value();value['url']='https://untrusted.invalid';file.write_text(json.dumps(value))
  with self.assertRaises(ValueError):w.request_data(file,os.getuid())
  file.unlink();target=self.root/'real';target.write_text(json.dumps(self.value()));file.symlink_to(target)
  with self.assertRaises(OSError):w.request_data(file,os.getuid())
 def test_fixed_command_preserves_key_and_forbids_forced_reconnect(self):
  process=Mock();process.wait.return_value=0
  with patch.object(w.subprocess,'check_output',return_value=b'2.3.8\n'),patch.object(w.subprocess,'Popen',return_value=process) as popen:
   w.execute_installer(b'#!/bin/sh\nexit 0\n','a'*40)
  args=popen.call_args.args[0];env=popen.call_args.kwargs['env']
  self.assertEqual(args[0],'sh');self.assertEqual(Path(args[1]).name,w.SCRIPT);self.assertEqual(env['EVOLUTION_MODE'],'update');self.assertEqual(env['EVOLUTION_FORCE_RECONNECT'],'0');self.assertNotIn('EVOLUTION_API_KEY',env);self.assertNotIn('EVOLUTION_CONFIRM_REINSTALL',env)
 def test_watcher_processes_queue_without_waiting_for_next_minute(self):
  (w.QUEUE/'pending.json').write_text('{}')
  with patch.object(w.time,'time',return_value=0),patch.object(w.time,'monotonic',side_effect=[0,0,59]),patch.object(w.time,'sleep'),patch.object(w.subprocess,'run') as run:
   w.watch()
  run.assert_called_once_with([w.sys.executable,str(w.HELPER)],check=False)
 def test_install_does_not_record_partial_release(self):
  with patch.object(w,'CRON',self.root/'cron'),patch.dict(os.environ,{'EVOLUTION_INSTALLER_SHA256':'d'*64}):
   w.install();self.assertFalse((self.root/'installed.json').exists());w.record_release()
  self.assertEqual(w.read(self.root/'installed.json')['installer_sha256'],'d'*64)
if __name__=='__main__':unittest.main()
