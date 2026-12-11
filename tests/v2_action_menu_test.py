from pathlib import Path
import shutil,subprocess,unittest
SCRIPT=Path(__file__).resolve().parents[1]/'install-7070-replace-v1.sh'
@unittest.skipUnless(shutil.which('sh'),'POSIX shell required')
class ActionMenuTests(unittest.TestCase):
 def run_menu(self,choice,exists=True,mode='apply',changed=False):
  block=SCRIPT.read_text(encoding='utf8').split('# V2-ACTION-MENU-BEGIN')[1].split('# V2-ACTION-MENU-END')[0]
  prefix="set -eu; EVOLUTION_MODE="+mode+"; UNINSTALL_REQUESTED=0; REINSTALL_REQUESTED="+('1' if changed else '0')+"; API_CONTAINER=evolution_v2_api; docker(){ return "+('0' if exists else '1')+"; }; "+chr(10)
  return subprocess.run(['sh'],input=prefix+block+chr(10)+"echo RESULT:$REINSTALL_REQUESTED",text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE) if choice is None else subprocess.run(['sh','-c',prefix+block+chr(10)+"echo RESULT:$REINSTALL_REQUESTED"],input=choice+chr(10),text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 def test_existing_v2_can_update_or_reinstall(self):
  self.assertIn('RESULT:0',self.run_menu('1').stdout);self.assertIn('RESULT:1',self.run_menu('2').stdout)
 def test_uninstall_is_explicit(self):
  self.assertIn('RESULT:0',self.run_menu('3').stdout)
 def test_cancel_and_invalid_do_not_continue(self):
  for choice,code in [('0',0),('invalid',1)]:
   r=self.run_menu(choice);self.assertEqual(r.returncode,code);self.assertNotIn('RESULT:',r.stdout)
 def test_detected_v2_is_explicit_and_pipe_output_has_no_ansi(self):
  r=self.run_menu('1');self.assertIn('CENARIO DETECTADO: Evolution V2',r.stdout);self.assertNotIn('\x1b',r.stdout)
 def test_default_is_safe_update(self):self.assertIn('RESULT:0',self.run_menu('').stdout)
 def test_fresh_v1_and_explicit_modes_do_not_prompt(self):
  for kw in [{'mode':'web-addon'},{'mode':'update'},{'mode':'reinstall'},{'changed':True}]:self.assertNotIn('Opcao [1]',self.run_menu('',**kw).stdout)
if __name__=='__main__':unittest.main()
