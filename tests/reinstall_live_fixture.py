"""Disposable CI only: prove quarantine and fresh volumes without any WhatsApp API."""
import importlib.util,json,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def run(*a,**kw):return subprocess.check_output(list(a),stderr=subprocess.STDOUT,universal_newlines=True,timeout=180,**kw).strip()
def main():
 if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('VPSCLOUD_CI_REINSTALL_TEST')!='1' or os.geteuid()!=0:raise ValueError('Disposable GitHub runner required')
 if Path('/opt/mk-auth').exists() or run('docker','ps','-aq'):raise ValueError('Runner is not empty; nothing changed')
 spec=importlib.util.spec_from_file_location('reinstall',ROOT/'evolution-reinstall.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 m.ROOT.mkdir(parents=True);(m.ROOT/'admin').mkdir();m.PROJECT.mkdir();(m.PROJECT/'evolution-v2.env').write_text('AUTHENTICATION_API_KEY=old-ci-key')
 (m.ROOT/'admin/config.php').write_text("<?php $conn=mysqli_connect('127.0.0.1:3307','root','ci-only-db','mkradius');")
 for p in m.targets()[1:]:
  if p.parent==m.CRON:p.write_text('old-ci-cron')
  else:p.mkdir(parents=True);(p/'old-credentials-marker').write_text('ci-only-old-pairing')
 oldpg='evolution_v2_postgres_data';oldredis='evolution_v2_redis_data';db='ci_native_mariadb';created=[]
 try:
  run('docker','run','-d','--name',db,'-p','127.0.0.1:3307:3306','-e','MARIADB_ROOT_PASSWORD=ci-only-db','-e','MARIADB_DATABASE=mkradius','mariadb:10.11');created.append(db)
  for i in range(60):
   try:run('php','-r',"$d=new mysqli('127.0.0.1','root','ci-only-db','mkradius',3307);if($d->connect_errno)exit(1);");break
   except subprocess.CalledProcessError:time.sleep(1)
  else:raise ValueError('CI native DB did not start')
  run('php','-r',"$d=new mysqli('127.0.0.1','root','ci-only-db','mkradius',3307);$d->query('CREATE TABLE sis_opcao(nome VARCHAR(100),valor VARCHAR(255))');$d->query(\"INSERT INTO sis_opcao VALUES ('wapp_servidor','evolution2_api'),('wapp_host','192.0.2.1:7070'),('wapp_login','ORIGIN'),('wapp_pass','old-ci-token')\");$d->query('CREATE TABLE billing_marker(id INT)');$d->query('INSERT INTO billing_marker VALUES (77)');")
  run('docker','network','create','evolution_v2_net')
  for volume in [oldpg,oldredis]:
   run('docker','volume','create',volume);run('docker','run','--rm','--network','none','-v',volume+':/data','alpine:3.20','sh','-c','echo old-private-state > /data/origin-marker')
  for name,volume,destination in [('evolution_v2_postgres',oldpg,'/var/lib/postgresql/data'),('evolution_v2_redis',oldredis,'/data')]:
   run('docker','run','-d','--name',name,'--restart','always','--network','evolution_v2_net','-v',volume+':'+destination,'alpine:3.20','sleep','3600');created.append(name)
  run('docker','run','-d','--name','evolution_v2_api','--restart','always','--network','evolution_v2_net','-p','127.0.0.1:7070:8080','-e','DATABASE_CONNECTION_URI=postgresql://ci:ci@evolution_v2_postgres:5432/evolution_api','-e','CACHE_REDIS_URI=redis://:ci@evolution_v2_redis:6379/0','-e','CACHE_REDIS_ENABLED=true','alpine:3.20','sleep','3600');created.append('evolution_v2_api')
  plan=Path('/run/ci-reinstall-plan.json');m.show_plan(plan)
  try:m.apply(plan)
  except ValueError as e:assert 'Confirmacao' in str(e)
  else:raise AssertionError('Missing confirmation must block reset')
  assert json.loads(run('docker','inspect','evolution_v2_api'))[0]['State']['Running']
  os.environ['EVOLUTION_CONFIRM_REINSTALL']='REINSTALAR';m.apply(plan)
  state=json.loads((m.PROJECT/m.STATE).read_text());archive=Path(state['archive'])
  originals=json.loads((archive/'containers.json').read_text())
  for c in originals:
   actual=json.loads(run('docker','inspect',c['Id']))[0];assert not actual['State']['Running'];assert actual['HostConfig']['RestartPolicy']['Name']=='no'
   created.append(actual['Name'].lstrip('/'))
  assert (archive/'00-vpscloud-evolution-v2/evolution-v2.env').read_text()=='AUTHENTICATION_API_KEY=old-ci-key'
  for key,old in [('postgres',oldpg),('redis',oldredis)]:
   assert state[key]!=old;run('docker','volume','create',state[key]);assert not run('docker','run','--rm','--network','none','-v',state[key]+':/data','alpine:3.20','sh','-c','ls -A /data')
   assert run('docker','run','--rm','--network','none','-v',old+':/data:ro','alpine:3.20','cat','/data/origin-marker')=='old-private-state'
  saved=m.native(m.native_credentials());assert saved['wapp_servidor']=='' and saved['wapp_login']=='' and saved['wapp_pass']==''
  result=run('php','-r',"$d=new mysqli('127.0.0.1','root','ci-only-db','mkradius',3307);echo $d->query('SELECT id FROM billing_marker')->fetch_row()[0];");assert result=='77'
  print('PASS real Docker quarantine: confirmation, stopped old containers, old volumes retained, fresh volumes empty, native WhatsApp disabled and billing untouched; no WhatsApp process or logout used')
 finally:
  for name in set(created):subprocess.run(['docker','rm','-f',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
if __name__=='__main__':main()
