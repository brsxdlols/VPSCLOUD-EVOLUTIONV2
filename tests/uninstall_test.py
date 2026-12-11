import importlib.util,types,unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('uninstaller',Path(__file__).resolve().parents[1]/'evolution-uninstall.py');u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
class UninstallTests(unittest.TestCase):
 def test_owned_names(self):
  for n in ['evolution_v2_api','evolution_v2_postgres','evolution_v2_api_reinstall_backup_extra_20261211_0','evolution_v2_api_before_monitor_20261211_1']:self.assertTrue(u.owned_name(n))
  for n in ['mysql','other_evolution_v2_api','evolution_v2_api_custom','evolution_api']:self.assertFalse(u.owned_name(n))
 def test_requires_typed_confirmation(self):
  r=types.SimpleNamespace(native_credentials=lambda:{'name':'mkradius','host':'localhost'},native=lambda db:{},hardware=lambda:{'address':'127.0.0.1'},ROOT=Path('/not-used'),session_lock=nullcontext)
  fake=types.SimpleNamespace()
  u.args=types.SimpleNamespace(apply=True)
  plan={'containers':['active'],'volumes':['owned'],'paths':[]}
  with patch.object(u,'load',side_effect=[r,fake]),patch.object(u,'inventory',return_value=plan),patch('builtins.open',unittest.mock.mock_open()),patch('builtins.input',return_value=''),patch.object(u.fcntl,'flock'),patch.object(u.os,'geteuid',return_value=0),patch.object(u,'run') as run:
   u.main();run.assert_not_called()
 def test_remote_context_rejected(self):
  with patch.dict(u.os.environ,{'DOCKER_HOST':'tcp://remote:2375'}):
   with self.assertRaisesRegex(ValueError,'Docker local'):u.inventory(None,None)
 def test_shared_volume_blocks_removal(self):
  import json
  root=types.SimpleNamespace(validate_paths=lambda:None,PROJECT=Path('/opt/vpscloud-evolution-v2'))
  legacy=types.SimpleNamespace(inventory=lambda:(None,[]),overlap=lambda a,b:False)
  inside={'Id':'owned','Name':'/evolution_v2_postgres','Config':{'Image':'postgres:15-alpine'},'Image':'pg','Mounts':[{'Type':'volume','Name':'evolution_v2_postgres_data'}]}
  other={'Id':'outside','Name':'/another-app','Mounts':[{'Type':'volume','Name':'evolution_v2_postgres_data'}]}
  def run(*args):
   if args[1:]==('ps','-aq'):return 'owned outside'
   if args[1]=='inspect':return json.dumps([inside,other])
   if args[1]=='volume':return 'evolution_v2_postgres_data'
   self.fail('Unexpected call '+str(args))
  with patch.dict(u.os.environ,{'DOCKER_HOST':'','DOCKER_CONTEXT':''}),patch.object(u,'paths',return_value=[]),patch.object(u,'run',side_effect=run):
   with self.assertRaisesRegex(ValueError,'compartilhado'):u.inventory(root,legacy)
 def test_no_logout_or_global_prune(self):
  source=Path(u.__file__).read_text(encoding='utf8')
  self.assertNotIn('/instance/logout',source);self.assertNotIn('system prune',source);self.assertNotIn('volume prune',source)
if __name__=='__main__':unittest.main()
