#!/usr/bin/env python3
"""Explicit, ownership-checked uninstall. Never logout a copied WhatsApp session."""
from pathlib import Path
import argparse,fcntl,importlib.util,json,os,re,shutil,subprocess,sys
BASE=Path(__file__).resolve().parent

def load(name):
 spec=importlib.util.spec_from_file_location(name,BASE/(name+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def run(*args):return subprocess.check_output(list(args),stderr=subprocess.DEVNULL,universal_newlines=True,timeout=60).strip()
def owned_name(name):return bool(re.fullmatch(r'evolution_v2_(?:api|redis|postgres)(?:_(?:reinstall_backup|before_monitor|rollback|monitor_failed|stopped|before_upgrade)_[A-Za-z0-9_-]+)?',name))
def paths(r):
 return r.targets()+[Path('/usr/local/sbin')/n for n in ('evolution-install-recibo','evolution-install-web-addon','evolution-install-monitor','evolution-reinstall.py','evolution-image-cleanup.py','evolution-web-update.py','evolution-qr-terminal','evolution-backup','evolution-reconnect')]+[Path('/root/evolution-v1-backups'),r.ARCHIVE,Path('/etc/cron.d/vpscloud-evolution-logrotate'),Path('/etc/cron.d/vpscloud-evolution-image-cleanup'),Path('/etc/cron.d/vpscloud-evolution-web-update'),Path('/var/lib/vpscloud-evolution-update'),Path('/etc/logrotate-vpscloud-evolution.conf'),Path('/etc/logrotate.d/vpscloud-evolution'),Path('/etc/logrotate.d/mkauth-recibo-evolution'),Path('/etc/logrotate-mkauth/recibo-evolution'),Path('/var/lib/logrotate/vpscloud-evolution.status'),Path('/var/log/vpscloud-evolution-cleanup.log')]
def inventory(r,v1):
 if os.environ.get('DOCKER_HOST','') not in ('','unix:///var/run/docker.sock') or os.environ.get('DOCKER_CONTEXT','default') not in ('','default'):raise ValueError('Desinstalacao exige Docker local padrao.')
 r.validate_paths()
 for p in paths(r):
  if p.is_symlink() or p.resolve()!=p:raise ValueError('Caminho gerenciado com alias; revise: '+str(p))
 ids=run('docker','ps','-aq').split();allinfo=json.loads(run('docker','inspect',*ids)) if ids else []
 selected=[x for x in allinfo if owned_name(x['Name'].lstrip('/'))]
 legacy,others=v1.inventory();old=v1.plan(legacy,others) if legacy else None
 if legacy:selected.append(legacy)
 selected_ids={x['Id'] for x in selected};outside=[x for x in allinfo if x['Id'] not in selected_ids]
 volumes=set(old['volumes'] if old else [])
 # Namespace reserved by this installer, including cold reinstall backups.
 volumes.update(x for x in run('docker','volume','ls','--format','{{.Name}}').splitlines() if re.fullmatch(r'evolution_v2_(?:postgres|redis)_data(?:_reinstall_[0-9]{8}-[0-9]{6}-[0-9a-f]{6})?',x))
 for x in selected:
  if x is legacy:continue
  name=x['Name'].lstrip('/');image=x['Config']['Image']
  if '_api' in name:
   if not (re.fullmatch(r'(?:evoapicloud|atendai|evolutionapi)/evolution-api(?:[:@].*)?',image) or re.fullmatch(r'(?:sha256:)?[a-f0-9]{12,64}',image)):raise ValueError('Imagem API nao reconhecida: '+name)
  elif not image.startswith(('postgres:','redis:')):raise ValueError('Imagem de dependencia nao reconhecida: '+name)
  for m in x.get('Mounts',[]):
   if m['Type']=='volume':
    n=m.get('Name','')
    if not re.fullmatch(r'evolution_v2_[A-Za-z0-9_.-]+',n):raise ValueError('Volume sem propriedade comprovada: '+n)
    volumes.add(n)
   elif m['Type']=='bind':
    p=Path(m['Source'])
    if p in (Path('/etc/localtime'),Path('/etc/timezone'),Path('/etc/ssl/certs')) and not m.get('RW',True):continue
    if not (p==r.PROJECT or r.PROJECT in p.parents) or p.resolve()!=p:raise ValueError('Bind inesperado: '+str(p))
   else:raise ValueError('Mount nao reconhecido.')
 roots=paths(r)+[Path(p) for p in old['roots']] if old else paths(r)
 for x in outside:
  for m in x.get('Mounts',[]):
   if m.get('Name') in volumes:raise ValueError('Volume compartilhado com outro container; remocao bloqueada.')
   if m.get('Type')=='bind' and any(v1.overlap(p,m['Source']) for p in roots):raise ValueError('Pasta compartilhada com outro container; remocao bloqueada.')
 networks=set(old['networks'] if old else [])|{'evolution_v2_net'}
 nets=[]
 for n in sorted(networks):
  try:ni=json.loads(run('docker','network','inspect',n))[0]
  except subprocess.CalledProcessError:continue
  if set(ni.get('Containers',{}))-selected_ids:raise ValueError('Rede compartilhada; remocao bloqueada.')
  nets.append(n)
 return {'containers':sorted(selected_ids),'volumes':sorted(volumes),'networks':nets,'paths':sorted(str(p) for p in roots if p.exists()),'images':sorted({x['Image'] for x in selected})}
def main():
 if os.geteuid()!=0:raise ValueError('Execute como root.')
 r=load('evolution-reinstall');v1=load('evolution-retire-v1')
 with r.session_lock():
  plan=inventory(r,v1);db=r.native_credentials()
  local=r.hardware()['address']
  if db.get('name')!='mkradius' or str(db.get('host','')).split(':')[0] not in ('localhost','127.0.0.1',local):raise ValueError('Banco nativo deve ser local; um clone nao pode alterar o banco da origem.')
  native=r.native(db)
  print('DESINSTALACAO COMPLETA LOCAL: V1/V2, containers ativos e backups, volumes/sessoes, addons, monitor e arquivos privados de backup.')
  print('Containers: %d; volumes: %d. Nenhum logout sera enviado ao WhatsApp.'%(len(plan['containers']),len(plan['volumes'])))
  print('Clientes, titulos, pagamentos e tabelas do MK-AUTH serao preservados. Imagens compartilhadas serao preservadas.')
  for p in plan['paths']:print('Remover: '+p)
  if not args.apply:return
  if input('Digite DESINSTALAR TUDO para apagar estes dados (Enter cancela): ').strip()!='DESINSTALAR TUDO':print('Cancelado.');return
  if inventory(r,v1)!=plan:raise ValueError('Inventario mudou; execute novamente.')
  if native.get('wapp_servidor') in ('evolution_api','evolution2_api'):
   r.native(db,{'wapp_servidor':'','wapp_host':'','wapp_login':'','wapp_pass':''})
  for p in [Path('/etc/cron.d/vpscloud-evolution-watchdog'),Path('/etc/cron.d/vpscloud-recibo-evolution')]:
   if p.exists():p.unlink()
  for user in ('root','www-data'):
   try:cron=run('crontab','-u',user,'-l')
   except subprocess.CalledProcessError:continue
   lines=[line for line in cron.splitlines() if not any(token in line for token in ('/opt/vpscloud-evolution-v2/','/Recibo_Evolution/enviozap.php','/Recibo_Evolution/limpar_tabela.php'))]
   if lines!=cron.splitlines():subprocess.run(['crontab','-u',user,'-'],input='\n'.join(lines)+'\n',universal_newlines=True,check=True)
  conf=Path('/etc/apache2/conf-available/vpscloud-evolution-addon.conf')
  if conf.exists():
   run('a2disconf','vpscloud-evolution-addon');run('apache2ctl','-t');run('service','apache2','reload');conf.unlink()
  menu=r.ROOT/'admin/addons/addon.js'
  if menu.is_file():
   s=menu.read_text();s=re.sub(r'/\* VPSCLOUD-(EVOLUTION|RECIBO)-BEGIN \*/.*?/\* VPSCLOUD-\1-END \*/','',s,flags=re.S);menu.write_text(s)
  for cid in plan['containers']:run('docker','update','--restart=no',cid)
  for cid in plan['containers']:run('docker','rm','-f',cid)
  for volume in plan['volumes']:run('docker','volume','rm',volume)
  for network in plan['networks']:run('docker','network','rm',network)
  for p in sorted((Path(p) for p in plan['paths']),key=lambda p:len(p.parts),reverse=True):
   if p.is_dir():shutil.rmtree(str(p))
   elif p.exists():p.unlink()
  # No force: Docker retains images used by anything else.
  for image in plan['images']:
   subprocess.run(['docker','image','rm',image],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  print('Evolution V1/V2 desinstalada. Dados do MK-AUTH preservados; nenhum logout solicitado.')
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');args=parser.parse_args()
 try:main()
 except Exception as e:print('ERRO: '+(str(e) if isinstance(e,ValueError) else 'Remocao interrompida. Revise o estado antes de continuar.'),file=sys.stderr);sys.exit(1)
