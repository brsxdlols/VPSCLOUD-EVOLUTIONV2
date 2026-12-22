import importlib.util,json,os,shutil,subprocess,tempfile,unittest
from pathlib import Path
from urllib.parse import quote
spec=importlib.util.spec_from_file_location('web_addon_native',Path(__file__).resolve().parents[1]/'evolution-install-web-addon.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
SOURCE=b"""<?php
class EVOLUTION2 {
 public $wapp_login;
 public function urls($name) {
  $this->wapp_login=$name;
  $wapp_login = $this->wapp_login;
  return ["/message/sendText/{$wapp_login}","/message/sendMedia/{$wapp_login}"];
 }
}
"""
@unittest.skipUnless(shutil.which('php') and os.name!='nt','PHP CLI on POSIX required')
class NativeTransportTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.file=self.root/'evolution2.php';self.file.write_bytes(SOURCE);self.backup=self.root/'backup'
 def test_encodes_instance_name_for_text_and_media_and_preserves_original(self):
  self.assertEqual(w.patch_native_transport(self.file,self.backup),'patched')
  self.assertEqual((self.backup/'native-evolution2-before.php').read_bytes(),SOURCE)
  for name in ['MKAUTH','Sim+ Telecom','Company / Branch',"Test O'Reilly",'S\u00e3o Jos\u00e9 + Filial']:
   value=self.root/'name.json';value.write_text(json.dumps(name))
   urls=json.loads(subprocess.check_output(['php','-r',"require $argv[1];$o=new EVOLUTION2();echo json_encode($o->urls(json_decode(file_get_contents($argv[2]),true)));",str(self.file),str(value)]))
   self.assertEqual(urls,['/message/sendText/'+quote(name,safe='-_.~'),'/message/sendMedia/'+quote(name,safe='-_.~')])
  saved=self.file.read_bytes();self.assertEqual(w.patch_native_transport(self.file,self.backup),'already-patched');self.assertEqual(self.file.read_bytes(),saved)
 def test_upgrades_previous_patch_and_accepts_encoded_identifier_without_doubling(self):
  old=SOURCE.replace(b'$wapp_login = $this->wapp_login;',b'$wapp_login = rawurlencode((string)$this->wapp_login);');self.file.write_bytes(old)
  self.assertEqual(w.patch_native_transport(self.file,self.backup),'patched')
  value=self.root/'name.json';value.write_text(json.dumps('Sim%2B%20Telecom'))
  urls=json.loads(subprocess.check_output(['php','-r',"require $argv[1];$o=new EVOLUTION2();echo json_encode($o->urls(json_decode(file_get_contents($argv[2]),true)));",str(self.file),str(value)]))
  self.assertEqual(urls,['/message/sendText/Sim%2B%20Telecom','/message/sendMedia/Sim%2B%20Telecom'])
 def test_unrecognized_vendor_format_is_preserved(self):
  self.file.write_bytes(b'<?php class Different {}');before=self.file.read_bytes()
  self.assertEqual(w.patch_native_transport(self.file,self.backup),'unrecognized');self.assertEqual(self.file.read_bytes(),before)
 def test_invalid_candidate_never_replaces_vendor_file(self):
  self.file.write_bytes(SOURCE+b' invalid syntax broken');before=self.file.read_bytes()
  with self.assertRaises(subprocess.CalledProcessError):w.patch_native_transport(self.file,self.backup)
  self.assertEqual(self.file.read_bytes(),before)
 def test_symlink_is_not_rewritten(self):
  link=self.root/'link.php';link.symlink_to(self.file)
  with self.assertRaises(ValueError):w.patch_native_transport(link,self.backup)
  self.assertEqual(self.file.read_bytes(),SOURCE)
if __name__=='__main__':unittest.main()
