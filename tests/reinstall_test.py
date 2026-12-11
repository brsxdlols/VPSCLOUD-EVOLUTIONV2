import importlib.util,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('reinstall',ROOT/'evolution-reinstall.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class ReinstallTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.base=Path(self.temp.name)
  for field,value in [('ROOT',self.base/'mk-auth'),('PROJECT',self.base/'project'),('ARCHIVE',self.base/'archives'),('CRON',self.base/'cron'),('SESSION_LOCK',self.base/'session-lock')]:
   p=patch.object(m,field,value);p.start();self.addCleanup(p.stop)
  m.ROOT.mkdir();m.PROJECT.mkdir();m.CRON.mkdir();(m.PROJECT/'evolution-v2.env').write_text('OLD_PRIVATE_KEY=keep-in-archive')
  for p in m.targets()[1:]:
   if p.parent==m.CRON:p.write_text('old cron')
   else:p.mkdir(parents=True);(p/'marker').write_text('old state')
  self.summary={'containerIds':{n:'id-'+n for n in m.NAMES},'volumes':{'pg':'old-pg','redis':'old-redis'},'port':'7070','hardware':{'schema':1,'uuidSha256':'a'*64,'macSha256':'b'*64,'interface':'eth1','address':'192.0.2.2'},'nativeHash':'opaque'}
  self.data={'summary':self.summary,'containers':[{'Id':'id-'+n,'State':{'Running':True}} for n in m.NAMES],'extras':[],'db':{},'native':{'wapp_servidor':'evolution2_api','wapp_pass':'old-token'}}
  self.plan=self.base/'plan';self.plan.write_text(json.dumps(self.summary));self.calls=[]
 def test_reinstall_is_never_implicit(self):
  with patch.object(m,'snapshot',return_value=self.data),patch.object(m,'run',side_effect=lambda a:self.calls.append(a)),patch.dict(os.environ,{'EVOLUTION_CONFIRM_REINSTALL':''}):
   with self.assertRaisesRegex(ValueError,'Confirmacao'):m.apply(self.plan)
  self.assertEqual(self.calls,[]);self.assertTrue((m.PROJECT/'evolution-v2.env').exists())
 def test_plan_is_read_only_for_existing_deployment(self):
  with patch.object(m,'snapshot',return_value=self.data),patch.object(m,'run') as run:m.show_plan(self.plan);run.assert_not_called()
  self.assertTrue((m.PROJECT/'evolution-v2.env').exists());self.assertFalse(m.ARCHIVE.exists())
 def test_new_volumes_and_archive_preserve_old_state(self):
  with patch.object(m,'snapshot',return_value=self.data),patch.object(m,'run',side_effect=lambda a:self.calls.append(a) or ''),patch.object(m,'native') as native,patch.dict(os.environ,{'EVOLUTION_CONFIRM_REINSTALL':'REINSTALAR'}):m.apply(self.plan)
  state=json.loads((m.PROJECT/m.STATE).read_text());archive=Path(state['archive']);self.assertIn('OLD_PRIVATE_KEY',(archive/'00-project/evolution-v2.env').read_text())
  self.assertTrue((archive/'native-whatsapp.json').exists());self.assertFalse((archive/'INCOMPLETE').exists());self.assertFalse((m.PROJECT/'evolution-v2.env').exists())
  self.assertTrue(state['postgres'].startswith('evolution_v2_postgres_data_reinstall_'));self.assertNotEqual(state['postgres'],'old-pg')
  self.assertEqual(len([a for a in self.calls if a[1]=='rename']),3);self.assertFalse(any('rm' in a or 'logout' in ' '.join(a) or 'start' in a for a in self.calls))
  update=native.call_args.args[1];self.assertEqual(update['wapp_servidor'],'');self.assertEqual(update['wapp_pass'],'');self.assertEqual(update['wapp_host'],'192.0.2.2:7070')
  self.assertFalse(m.SESSION_LOCK.exists())
 def test_changed_state_aborts_before_stopping_containers(self):
  changed=dict(self.data,summary=dict(self.summary,port='9999'))
  with patch.object(m,'snapshot',return_value=changed),patch.object(m,'run') as run,patch.dict(os.environ,{'EVOLUTION_CONFIRM_REINSTALL':'REINSTALAR'}):
   with self.assertRaisesRegex(ValueError,'Estado mudou'):m.apply(self.plan)
   run.assert_not_called()
 def test_failure_never_restarts_copied_sessions(self):
  with patch.object(m,'snapshot',return_value=self.data),patch.object(m,'run',side_effect=lambda a:self.calls.append(a) or ''),patch.object(m,'native',side_effect=ValueError('native failure')),patch.dict(os.environ,{'EVOLUTION_CONFIRM_REINSTALL':'REINSTALAR'}):
   with self.assertRaisesRegex(ValueError,'native failure'):m.apply(self.plan)
  self.assertTrue((m.PROJECT/'evolution-v2.env').exists());self.assertFalse(any('start' in a for a in self.calls));self.assertTrue(list(m.ARCHIVE.glob('*/INCOMPLETE')))
 def test_identity_ignores_ip_but_detects_uuid_or_mac(self):
  identity=self.summary['hardware'];self.assertFalse(m.changed(identity,dict(identity,address='192.0.2.55')))
  self.assertTrue(m.changed(identity,dict(identity,uuidSha256='c'*64)));self.assertTrue(m.changed(identity,dict(identity,macSha256='c'*64)))
 def test_unknown_identity_is_not_replaced(self):
  (m.PROJECT/m.IDENTITY).write_text(json.dumps(self.summary['hardware']))
  with patch.object(m,'hardware',return_value=dict(self.summary['hardware'],uuidSha256='f'*64)):
   with self.assertRaisesRegex(ValueError,'preservada'):m.record_identity()
  self.assertEqual(json.loads((m.PROJECT/m.IDENTITY).read_text()),self.summary['hardware'])
if __name__=='__main__':unittest.main()
