import importlib.util,types,unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('uninstaller',Path(__file__).resolve().parents[1]/'evolution-uninstall.py');u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
class UninstallTests(unittest.TestCase):
 def test_owned_names(self):
  for n in ['evolution_v2_api','evolution_v2_postgres','evolution_v2_api_reinstall_backup_extra_20261211_0','evolution_v2_api_before_monitor_20261211_1']:self.assertTrue(u.owned_name(n))
  for n in ['mysql','other_evolution_v2_api','evolution_v2_api_custom','evolution_api']:self.assertFalse(u.owned_name(n))
 def test_requires_typed_confirmation(self):
  r=types.SimpleNamespace(native_credentials=lambda:{},native=lambda db:{},ROOT=Path('/not-used'))
  fake=types.SimpleNamespace()
  u.args=types.SimpleNamespace(apply=True)
  plan={'containers':['active'],'volumes':['owned'],'paths':[]}
  with patch.object(u,'load',side_effect=[r,fake]),patch.object(u,'inventory',return_value=plan),patch('builtins.open',unittest.mock.mock_open()),patch('builtins.input',return_value=''),patch.object(u.fcntl,'flock'),patch.object(u.os,'geteuid',return_value=0),patch.object(u,'run') as run:
   u.main();run.assert_not_called()
 def test_remote_context_rejected(self):
  with patch.dict(u.os.environ,{'DOCKER_HOST':'tcp://remote:2375'}):
   with self.assertRaisesRegex(ValueError,'Docker local'):u.inventory(None,None)
 def test_no_logout_or_global_prune(self):
  source=Path(u.__file__).read_text(encoding='utf8')
  self.assertNotIn('/instance/logout',source);self.assertNotIn('system prune',source);self.assertNotIn('volume prune',source)
if __name__=='__main__':unittest.main()
