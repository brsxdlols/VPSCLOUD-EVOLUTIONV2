#!/usr/bin/env python3
"""Root-only fixed-repository update worker. Web requests supply no commands or URLs."""
from pathlib import Path
import argparse,fcntl,grp,hashlib,json,os,pwd,re,secrets,signal,stat,subprocess,sys,time,urllib.request
ROOT=Path('/var/lib/vpscloud-evolution-update')
QUEUE=ROOT/'requests'
REPO='brsxdlols/VPSCLOUD-EVOLUTIONV2'
SCRIPT='install-7070-replace-v1.sh'
GITHUB='https://api.github.com/repos/'+REPO
RAW='https://raw.githubusercontent.com/'+REPO
HELPER=Path('/usr/local/sbin/evolution-web-update.py')
CRON=Path('/etc/cron.d/vpscloud-evolution-web-update')
def atomic(path,value):
 temp=path.with_name(path.name+'.'+secrets.token_hex(8)+'.tmp');temp.write_text(json.dumps(value,ensure_ascii=False));os.chmod(str(temp),0o640);os.chown(str(temp),0,grp.getgrnam('www-data').gr_gid);os.replace(str(temp),str(path))
 if path==ROOT/'status.json' and re.fullmatch('[a-f0-9]{32}',value.get('request_id','')):
  results=ROOT/'results';results.mkdir(mode=0o750,exist_ok=True);os.chown(str(results),0,grp.getgrnam('www-data').gr_gid);atomic(results/(value['request_id']+'.json'),value)
def install(start=False):
 gid=grp.getgrnam('www-data').gr_gid
 for path,mode in [(ROOT,0o750),(QUEUE,0o2770),(ROOT/'results',0o750)]:
  if path.is_symlink() or path.resolve()!=path:raise ValueError('Diretorio de atualizacao inesperado.')
  path.mkdir(parents=True,exist_ok=True);os.chown(str(path),0,gid);os.chmod(str(path),mode)
 if not (ROOT/'status.json').exists():atomic(ROOT/'status.json',{'phase':'idle','message':'Clique em Verificar atualizacoes.','updated_at':int(time.time())})
 cache=ROOT/'release-cache.json'
 if cache.exists():cache.unlink()
 CRON.write_text('SHELL=/bin/sh\nPATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin\n* * * * * root /usr/bin/python3 /usr/local/sbin/evolution-web-update.py --watch >> /var/log/vpscloud-evolution-cleanup.log 2>&1\n');os.chmod(str(CRON),0o644)
 if start:subprocess.Popen([sys.executable,str(HELPER),'--watch'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
def record_release():
 installer_hash=os.environ.get('EVOLUTION_INSTALLER_SHA256','');release=os.environ.get('EVOLUTION_RELEASE_SHA','')
 if re.fullmatch('[a-f0-9]{64}',installer_hash):atomic(ROOT/'installed.json',{'installer_sha256':installer_hash,'sha':release if re.fullmatch('[a-f0-9]{40}',release) else '', 'installed_at':int(time.time())})

def remote(url,limit=2097152):
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 request=urllib.request.Request(url,headers={'User-Agent':'VPSCloud-Evolution-Updater','Accept':'application/vnd.github+json'})
 with opener.open(request,timeout=25) as response:
  data=response.read(limit+1)
 if len(data)>limit:raise ValueError('Resposta de atualizacao maior que o esperado.')
 return data
def latest():
 cache=read(ROOT/'release-cache.json')
 source_file=ROOT/'release-cache.sh'
 if time.time()-cache.get('checked_at',0)<300 and re.fullmatch('[a-f0-9]{40}',cache.get('sha','')) and cache.get('api_version') and source_file.is_file():
  source=source_file.read_bytes()
  if hashlib.sha256(source).hexdigest()==cache.get('installer_sha256'):return {k:cache[k] for k in ('sha','installer_sha256','api_version')},source
 info=json.loads(remote(GITHUB+'/commits/main',4194304));sha=info.get('sha','')
 if not re.fullmatch('[a-f0-9]{40}',sha):raise ValueError('Referencia de atualizacao invalida.')
 source=remote(RAW+'/'+sha+'/'+SCRIPT)
 if not source.startswith(b'#!/bin/sh\n'):raise ValueError('Instalador publicado invalido.')
 metadata=json.loads(remote(RAW+'/'+sha+'/release.json'));target=metadata.get('api_version','')
 if not re.fullmatch(r'2\.\d+\.\d+',target):raise ValueError('Versao publicada invalida.')
 release={'sha':sha,'installer_sha256':hashlib.sha256(source).hexdigest(),'api_version':target}
 temp=ROOT/'release-cache.tmp';temp.write_bytes(source);os.chmod(str(temp),0o600);os.replace(str(temp),str(source_file));atomic(ROOT/'release-cache.json',dict(release,checked_at=int(time.time())))
 return release,source
def read(path,default=None):
 try:return json.loads(path.read_text())
 except FileNotFoundError:return default or {}
def request_data(path,web_uid):
 # Reject symlinks, large inputs, untrusted owners and command/URL-bearing payloads.
 fd=os.open(str(path),os.O_RDONLY|os.O_NOFOLLOW)
 try:
  info=os.fstat(fd)
  if not stat.S_ISREG(info.st_mode) or info.st_size>4096 or info.st_uid not in (0,web_uid):raise ValueError('Pedido invalido.')
  with os.fdopen(fd,'r') as stream:fd=-1;value=json.load(stream)
 finally:
  if fd!=-1:os.close(fd)
 if set(value)-{'id','action','actor','created_at','sha'}:raise ValueError('Campos inesperados no pedido.')
 if value.get('id')!=path.stem or not re.fullmatch('[a-f0-9]{32}',value.get('id','')):raise ValueError('Identificador invalido.')
 if value.get('action') not in ('check','update') or not isinstance(value.get('actor'),str) or not 1<=len(value['actor'])<=255:raise ValueError('Acao invalida.')
 created=value.get('created_at')
 if not isinstance(created,int) or abs(time.time()-created)>900:raise ValueError('Pedido expirado.')
 if value['action']=='update' and not re.fullmatch('[a-f0-9]{40}',value.get('sha','')):raise ValueError('Versao solicitada invalida.')
 return value
STAGES={'prepare':'Preparando atualizacao','image':'Conferindo imagem da API','backup':'Criando backup','backup_check':'Verificando backup','rehearsal':'Validando migracao em copia isolada','switch':'Instalando nova API','api_health':'Validando inicializacao da API','monitor':'Atualizando monitor','web':'Atualizando painel','receipts':'Atualizando recibos','finish':'Executando verificacoes finais','rollback':'Recuperando a instalacao anterior'}

def publish_progress(folder):
 state=read(ROOT/'status.json')
 if state.get('phase')!='updating':return
 now=int(time.time());stage=state.get('stage','prepare')
 log=folder/'installer.log'
 if log.exists():
  with log.open('rb') as stream:
   stream.seek(0,2);size=stream.tell();stream.seek(max(0,size-65536));tail=stream.read().decode('utf8','replace')
  for code in re.findall(r'^VPSCLOUD_PROGRESS:([a-z_]+)$',tail,re.M):
   if code in STAGES:stage=code
 changed=stage!=state.get('stage')
 atomic(ROOT/'status.json',dict(state,stage=stage,stage_label=STAGES.get(stage,STAGES['prepare']),stage_updated_at=now if changed else state.get('stage_updated_at',now),heartbeat_at=now,updated_at=now))

def execute_installer(source,sha):
 if Path('/run/lock/vpscloud-evolution-install.lock').exists():raise ValueError('Outro instalador esta em execucao. Tente novamente depois.')
 # Never let a dashboard request force a reinstall, logout or unsupported API transition.
 version=subprocess.check_output(['docker','exec','evolution_v2_api','node','-p',"String(require('/evolution/package.json').version).replace(/^v/,'')"],stderr=subprocess.DEVNULL,timeout=20).decode().strip()
 if version not in ('2.3.4','2.3.7','2.3.8'):raise ValueError('Esta versao da API requer revisao pelo administrador antes de atualizar.')
 folder=ROOT/('job-'+sha[:12]+'-'+secrets.token_hex(5));folder.mkdir(mode=0o700)
 file=folder/SCRIPT;file.write_bytes(source);os.chmod(str(file),0o700)
 env=dict(os.environ,EVOLUTION_MODE='update',EVOLUTION_FORCE_RECONNECT='0',EVOLUTION_RELEASE_SHA=sha);env.pop('EVOLUTION_API_KEY',None);env.pop('EVOLUTION_CONFIRM_REINSTALL',None)
 with (folder/'installer.log').open('wb') as log:
  process=subprocess.Popen(['sh',str(file)],env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  deadline=time.monotonic()+1200
  try:
   while True:
    publish_progress(folder)
    try:result=process.wait(timeout=min(5,max(.1,deadline-time.monotonic())));break
    except subprocess.TimeoutExpired:
     if time.monotonic()>=deadline:raise
   publish_progress(folder)
  except subprocess.TimeoutExpired:
   os.killpg(process.pid,signal.SIGTERM)
   try:process.wait(timeout=20)
   except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait()
   raise ValueError('Atualizacao excedeu o prazo. Solicite ao administrador a revisao do log protegido.')
 if result:raise ValueError('Atualizacao interrompida (codigo '+str(result)+'). Solicite ao administrador a revisao do log protegido.')
 # Keep the last three private job logs; native data backups have their own lifecycle.
 jobs=sorted((p for p in ROOT.glob('job-*') if p.is_dir() and not p.is_symlink()),key=lambda p:p.stat().st_mtime,reverse=True)
 import shutil
 for stale in jobs[3:]:shutil.rmtree(str(stale))
 return folder
def process(value):
 state=read(ROOT/'status.json');installed=read(ROOT/'installed.json')
 common={'request_id':value['id'],'actor':value['actor'],'updated_at':int(time.time())}
 if value['action']=='check':
  atomic(ROOT/'status.json',dict(common,phase='checking',message='Consultando atualizacoes publicadas...'))
  release,source=latest();version=api_version();target=release.get('api_version',version);current=installed.get('installer_sha256')==release['installer_sha256'] and version==target
  atomic(ROOT/'status.json',dict(common,phase='current' if current else 'available',message='Sua instalacao ja esta atualizada. Nenhuma atualizacao foi necessaria.' if current else 'Atualizacao disponivel.',checked_at=int(time.time()),api_version=version,target_api_version=target,api_upgrade=version!=target,installed_at=installed.get('installed_at'),latest_sha=release['sha'],latest_installer_sha256=release['installer_sha256'],installed_sha=installed.get('sha','')))
  return
 if state.get('latest_sha')!=value['sha'] or not state.get('latest_installer_sha256'):raise ValueError('Verifique as atualizacoes novamente antes de confirmar.')
 if state.get('phase') not in ('available','error'):raise ValueError('Nenhuma atualizacao confirmada esta disponivel. Verifique novamente.')
 source=remote(RAW+'/'+value['sha']+'/'+SCRIPT)
 if hashlib.sha256(source).hexdigest()!=state['latest_installer_sha256']:raise ValueError('O instalador nao corresponde a versao consultada.')
 atomic(ROOT/'status.json',dict(common,phase='updating',message='Atualizando Evolution e addons. Aguarde...',stage='prepare',stage_label=STAGES['prepare'],started_at=int(time.time()),stage_updated_at=int(time.time()),heartbeat_at=int(time.time()),latest_sha=value['sha'],latest_installer_sha256=state['latest_installer_sha256']))
 execute_installer(source,value['sha'])
 atomic(ROOT/'installed.json',{'sha':value['sha'],'installer_sha256':hashlib.sha256(source).hexdigest(),'installed_at':int(time.time())})
 atomic(ROOT/'status.json',dict(common,phase='success',message='Atualizacao concluida. Recarregue a pagina.',updated_at=int(time.time()),finished_at=int(time.time()),latest_sha=value['sha'],installed_sha=value['sha']))
def watch():
 # Cron renews this short-lived watcher. No network activity when the queue is empty.
 with (ROOT/'watch.lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return
  until=time.monotonic()+max(0,58-time.time()%60)
  while time.monotonic()<until and QUEUE.is_dir():
   if next(QUEUE.glob('*.json'),None) is not None:subprocess.run([sys.executable,str(HELPER)],check=False)
   time.sleep(1)

def api_version():
 try:return subprocess.check_output(['docker','exec','evolution_v2_api','node','-p',"require('/evolution/package.json').version"],stderr=subprocess.DEVNULL,timeout=10).decode().strip()
 except Exception:return ''

def main():
 if os.geteuid()!=0:raise ValueError('Execute como root.')
 os.umask(0o077)
 if '--install' in sys.argv:install(start=True);return
 if '--record-release' in sys.argv:record_release();return
 if not QUEUE.is_dir() or QUEUE.is_symlink() or ROOT.resolve()!=ROOT:return
 if '--watch' in sys.argv:watch();return
 with (ROOT/'worker.lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return
  previous=read(ROOT/'status.json')
  if previous.get('phase') in ('checking','updating') and not Path('/run/lock/vpscloud-evolution-install.lock').exists() and time.time()-previous.get('updated_at',0)>60:
   atomic(ROOT/'status.json',dict(previous,phase='error',message='Operacao interrompida. Verifique novamente antes de atualizar.'))
  for result in (ROOT/'results').glob('*.json'):
   if not result.is_symlink() and time.time()-result.stat().st_mtime>86400:result.unlink()
  web_uid=pwd.getpwnam('www-data').pw_uid
  for path in sorted(QUEUE.glob('*.json'))[:20]:
   try:value=request_data(path,web_uid)
   except Exception:
    if path.is_symlink() or path.is_file():path.unlink()
    continue
   path.unlink() # Claim once; a failed update is never retried without another user action.
   try:process(value)
   except Exception as error:
    previous=read(ROOT/'status.json');atomic(ROOT/'status.json',{'phase':'error','message':str(error) if isinstance(error,ValueError) else 'Nao foi possivel concluir a operacao. Tente verificar novamente.','request_id':value['id'],'updated_at':int(time.time()),'latest_sha':previous.get('latest_sha',''),'latest_installer_sha256':previous.get('latest_installer_sha256','')})
   jobs=sorted((p for p in ROOT.glob('job-*') if p.is_dir() and not p.is_symlink()),key=lambda p:p.stat().st_mtime,reverse=True)
   import shutil
   for stale in jobs[3:]:shutil.rmtree(str(stale))
   break
if __name__=='__main__':
 try:main()
 except Exception:print('Evolution: trabalhador de atualizacao indisponivel; revise o servico protegido.',file=sys.stderr);sys.exit(1)
