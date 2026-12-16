#!/usr/bin/env python3
"""Explicit local Evolution reinstall. Archive owned state; never logout WhatsApp."""
from pathlib import Path
from contextlib import contextmanager
import argparse,hashlib,json,os,re,secrets,shutil,subprocess,sys,time,urllib.parse
ROOT=Path('/opt/mk-auth')
PROJECT=Path('/opt/vpscloud-evolution-v2')
ARCHIVE=Path('/opt/vpscloud-evolution-reinstall-backups')
CRON=Path('/etc/cron.d')
NAMES=('evolution_v2_api','evolution_v2_redis','evolution_v2_postgres')
IDENTITY='installation-identity.json'
STATE='fresh-volume-state.json'
SESSION_LOCK=Path('/run/lock/vpscloud-evolution-session.lock')

@contextmanager
def session_lock(path=None):
    path=Path(path) if path is not None else SESSION_LOCK
    if path.is_symlink():raise ValueError('Lock de sessao com symlink; revise manualmente.')
    if path.is_file():
        # Older uninstallers used flock on a file; mkdir-based helpers saw it as busy forever.
        import fcntl,stat
        with path.open('r+') as previous:
            try:fcntl.flock(previous.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise ValueError('Operacao de sessao realmente em andamento.')
            before=os.fstat(previous.fileno());current=path.lstat()
            if not stat.S_ISREG(before.st_mode) or before.st_size!=0 or before.st_nlink!=1 or (before.st_dev,before.st_ino)!=(current.st_dev,current.st_ino):raise ValueError('Lock legado inesperado; revise manualmente.')
            path.unlink()
            try:path.mkdir(mode=0o700)
            except FileExistsError:raise ValueError('Outra operacao adquiriu o lock; tente novamente.')
    else:
        try:path.mkdir(mode=0o700)
        except FileExistsError:raise ValueError('Operacao de sessao em andamento ou diretorio de lock pendente.')
    try:yield
    finally:path.rmdir()

def run(args,**kw):return subprocess.check_output(args,stderr=subprocess.DEVNULL,universal_newlines=True,timeout=30,**kw).strip()
def digest(value):return hashlib.sha256(value.strip().lower().encode()).hexdigest()
def atomic(path,value,mode=0o600):
    temp=path.with_name(path.name+'.tmp');temp.write_text(json.dumps(value,indent=2));os.chmod(str(temp),mode);os.replace(str(temp),str(path))
def hardware():
    route=json.loads(run(['ip','-j','route','get','1.1.1.1']))
    row=next((r for r in route if r.get('dev') and (r.get('prefsrc') or r.get('src'))),{})
    dev=row.get('dev','')
    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,32}',dev):raise ValueError('Interface principal nao identificada.')
    mac=(Path('/sys/class/net')/dev/'address').read_text().strip().lower()
    if not re.fullmatch(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}',mac) or mac=='00:00:00:00:00:00':raise ValueError('MAC da VM indisponivel.')
    try:uuid=Path('/sys/class/dmi/id/product_uuid').read_text().strip().lower()
    except OSError:uuid=''
    valid=re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',uuid) and set(uuid.replace('-','')) not in ({'0'},{'f'})
    return {'schema':1,'uuidSha256':digest(uuid) if valid else None,'macSha256':digest(mac),'interface':dev,'address':row.get('prefsrc') or row.get('src')}
def changed(reference,current):
    if reference.get('schema')!=1 or not re.fullmatch(r'[0-9a-f]{64}',str(reference.get('macSha256',''))):raise ValueError('Referencia de identidade invalida. Revise antes de continuar.')
    if reference.get('uuidSha256') is not None and not re.fullmatch(r'[0-9a-f]{64}',str(reference['uuidSha256'])):raise ValueError('UUID registrado invalido.')
    if reference.get('uuidSha256') and not current.get('uuidSha256'):raise ValueError('UUID antes registrado ficou indisponivel. Nenhum reset foi autorizado.')
    return reference['macSha256']!=current['macSha256'] or bool(reference.get('uuidSha256') and reference['uuidSha256']!=current['uuidSha256'])
def check_identity():
    path=PROJECT/IDENTITY
    if not path.exists():return False
    result=changed(json.loads(path.read_text()),hardware())
    if result:print('ATENCAO: identidade da VM/MAC mudou. Pode ser clone ou alteracao de hardware; reinstalacao exige confirmacao.')
    return result
def record_identity():
    current=hardware();path=PROJECT/IDENTITY
    if path.exists():
        if changed(json.loads(path.read_text()),current):raise ValueError('Identidade diferente: referencia original preservada.')
        return
    atomic(path,dict(current,registeredAt=int(time.time())))
    print('Identidade da instalacao registrada para comparar futuras clonagens. Clones anteriores sem referencia exigem modo reinstalacao explicito.')
CONEXAO_KEYS=('CONHOSTNAME','CONUSERNAME','CONPASSWRD','CONDATABASE')
def conexao_constants(text):
    # MK-AUTH 26.x: admin/config.php is encoded; include/conexao.php holds literal define() constants.
    found={}
    for m in re.finditer(r'define\s*\(\s*([\x22\x27])(CON[A-Z]+)\1\s*,\s*([\x22\x27])([^\x22\x27\r\n]*)\3\s*\)',text):
        if m[2] not in CONEXAO_KEYS:continue
        if '\\' in m[4] or '$' in m[4] or found.get(m[2],m[4])!=m[4]:return None
        found[m[2]]=m[4]
    if set(found)!=set(CONEXAO_KEYS) or found['CONDATABASE']!='mkradius':return None
    return dict(zip(('host','user','password','name'),(found[k] for k in CONEXAO_KEYS)))
def native_credentials():
    private=os.environ.get('EVOLUTION_NATIVE_DB_CONFIG')
    if private:return json.loads(Path(private).read_text())
    text=(ROOT/'admin/config.php').read_text(errors='replace')
    pattern=r'mysqli_connect\s*\(\s*([\x22\x27])(.*?)\1\s*,\s*([\x22\x27])(.*?)\3\s*,\s*([\x22\x27])(.*?)\5\s*,\s*([\x22\x27])(.*?)\7\s*\)'
    for m in re.finditer(pattern,text,re.S):
        values=[m[i] for i in (2,4,6,8)]
        if values[3]=='mkradius' and not any('\\' in v or '$' in v or '\n' in v for v in values):return dict(zip(('host','user','password','name'),values))
    conexao=ROOT/'include/conexao.php'
    if conexao.is_file() and not conexao.is_symlink():
        found=conexao_constants(conexao.read_text(errors='replace'))
        if found:return found
    raise ValueError('Conexao nativa nao reconhecida. Nenhum dado alterado; forneca EVOLUTION_NATIVE_DB_CONFIG privado.')
PHP_NATIVE=r'''$d=json_decode(stream_get_contents(STDIN),true);mysqli_report(MYSQLI_REPORT_OFF);$c=new mysqli($d['db']['host'],$d['db']['user'],$d['db']['password'],$d['db']['name']);if($c->connect_errno)exit(1);$q=$c->query("SELECT nome,valor FROM sis_opcao WHERE nome IN ('wapp_servidor','wapp_host','wapp_login','wapp_pass','libzap')");if(!$q)exit(2);$s=[];while($r=$q->fetch_assoc())$s[$r['nome']]=$r['valor'];if(isset($d['update'])){if(!$c->begin_transaction())exit(3);$stmt=$c->prepare('UPDATE sis_opcao SET valor=? WHERE nome=?');if(!$stmt)exit(4);foreach($d['update'] as $k=>$v){$stmt->bind_param('ss',$v,$k);if(!$stmt->execute()){$c->rollback();exit(5);}}if(!$c->commit())exit(6);}echo json_encode($s);'''
def native(db,update=None):
    payload={'db':db}
    if update is not None:payload['update']=update
    r=subprocess.run(['php','-r',PHP_NATIVE],input=json.dumps(payload),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,universal_newlines=True,timeout=20)
    if r.returncode:raise ValueError('Nao foi possivel validar/atualizar a configuracao WhatsApp nativa. Nenhum banco financeiro sera removido.')
    value=json.loads(r.stdout)
    if not isinstance(value,dict):raise ValueError('Configuracao WhatsApp invalida.')
    return value

def validate_paths():
    for root in (ROOT,PROJECT,ARCHIVE,ARCHIVE.parent):
        if root.is_symlink() or root.resolve()!=root:raise ValueError('Caminho padrao com symlink/alias: revisao manual necessaria.')
    for p in targets():
        if p.is_symlink():raise ValueError('Caminho gerenciado com symlink: '+str(p))

def targets():return [PROJECT,ROOT/'admin/addons/evolution',ROOT/'dados/evolution',ROOT/'admin/addons/Recibo_Evolution',ROOT/'dados/Recibo_Evolution',CRON/'vpscloud-evolution-watchdog',CRON/'vpscloud-recibo-evolution']
def snapshot():
    if os.environ.get('DOCKER_HOST','') not in ('','unix:///var/run/docker.sock') or os.environ.get('DOCKER_CONTEXT','default') not in ('','default'):raise ValueError('Reinstalacao exige Docker local padrao.')
    validate_paths()
    if not (PROJECT/'evolution-v2.env').is_file():raise ValueError('Instalacao padrao ausente; use o modo normal para instalar.')
    values=json.loads(run(['docker','inspect',*NAMES]))
    info={v['Name'].lstrip('/'):v for v in values}
    if set(info)!=set(NAMES):raise ValueError('Containers padrao incompletos; revisao supervisionada necessaria.')
    for v in values:
        if v['HostConfig'].get('NetworkMode')!='evolution_v2_net':raise ValueError('Rede Docker nao padrao: nenhuma alteracao aplicada.')
    api=info[NAMES[0]]
    environment=dict(x.split('=',1) for x in api['Config'].get('Env',[]) if '=' in x)
    pg=urllib.parse.urlsplit(environment.get('DATABASE_CONNECTION_URI',''))
    redis=urllib.parse.urlsplit(environment.get('CACHE_REDIS_URI',''))
    if pg.hostname!=NAMES[2] or pg.path!='/evolution_api' or redis.hostname!=NAMES[1] or environment.get('CACHE_REDIS_ENABLED')!='true':raise ValueError('Backend externo ou nao padrao: reinstalacao local bloqueada.')
    binds=(api['HostConfig'].get('PortBindings') or {}).get('8080/tcp') or []
    expected=os.environ.get('EVOLUTION_PORT','7070')
    if not any(b.get('HostPort')==expected for b in binds):raise ValueError('Porta diferente da instalacao. Informe EVOLUTION_PORT corretamente.')
    volumes={}
    for name,dest in [(NAMES[1],'/data'),(NAMES[2],'/var/lib/postgresql/data')]:
        mount=next((m for m in info[name]['Mounts'] if m['Destination']==dest),None)
        if not mount or mount['Type']!='volume' or not mount.get('Name'):raise ValueError('Dados Docker fora de volume nomeado: revisao manual necessaria.')
        volumes[name]=mount['Name']
    all_ids=run(['docker','ps','-aq']).splitlines();all_info=json.loads(run(['docker','inspect',*all_ids])) if all_ids else []
    owned=set(volumes.values());extras=[]
    for v in all_info:
        name=v['Name'].lstrip('/')
        if name in NAMES:continue
        if v['State']['Running'] and any(m.get('Name') in owned for m in v.get('Mounts',[])):raise ValueError('Volume compartilhado com outro container ativo; reinstalacao bloqueada.')
        if re.fullmatch(r'evolution_v2_api_(?:before_monitor_|rollback_|monitor_failed_|stopped_|before_upgrade_)[A-Za-z0-9_-]+',name):extras.append(v)
    if shutil.disk_usage(PROJECT).free<2*1024**3:raise ValueError('Mantenha pelo menos 2 GiB livres para a nova instalacao. Dados antigos serao preservados.')
    db=native_credentials()
    local=hardware()['address']
    if db.get('name')!='mkradius' or str(db.get('host','')).split(':')[0] not in ('localhost','127.0.0.1',local):raise ValueError('Conexao nativa deve ser local; um clone nao pode alterar banco da origem.')
    settings=native(db)
    if db.get('name')!='mkradius':raise ValueError('Banco nativo nao reconhecido.')
    summary={'containerIds':{n:info[n]['Id'] for n in NAMES},'volumes':volumes,'port':expected,'hardware':hardware(),'nativeHash':hashlib.sha256(json.dumps(settings,sort_keys=True).encode()).hexdigest()}
    return {'summary':summary,'containers':values,'extras':extras,'db':db,'native':settings}

def show_plan(path):
    data=snapshot();atomic(path,data['summary'])
    print('Reinstalacao SOMENTE da Evolution local: API, PostgreSQL, Redis e addons Evolution/Recibo.')
    print('Containers antigos ficarao parados, sem reinicio automatico; volumes antigos e arquivos serao preservados em backup privado.')
    print('Serao criados bancos/volumes e credenciais novos. Instancias anteriores nao serao reutilizadas. Novo QR sera necessario.')
    print('Configuracao de envio WhatsApp Evolution sera desativada. Clientes, titulos, pagamentos e demais dados do MK-AUTH nao serao apagados.')
    print('Nenhum logout/revogacao sera enviado ao WhatsApp da origem.')
def apply(path):
    if os.environ.get('EVOLUTION_CONFIRM_REINSTALL')!='REINSTALAR':raise ValueError('Confirmacao explicita REINSTALAR ausente.')
    data=snapshot();review=json.loads(path.read_text())
    if review!=data['summary']:raise ValueError('Estado mudou desde a revisao. Reabra a reinstalacao; nenhum dado alterado.')
    guard=session_lock();guard.__enter__()
    stamp=time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3)
    backup=ARCHIVE/stamp
    try:
        ARCHIVE.mkdir(mode=0o700,exist_ok=True);os.chmod(str(ARCHIVE),0o700);backup.mkdir(mode=0o700)
        atomic(backup/'containers.json',data['containers']+data['extras']);atomic(backup/'native-whatsapp.json',data['native']);atomic(backup/'plan.json',review)
        (backup/'INCOMPLETE').write_text('Se falhar, mantenha containers antigos parados. Nao restaure sessoes copiadas em rede.');os.chmod(str(backup/'INCOMPLETE'),0o600)
        old=data['containers']+data['extras']
        for v in old:run(['docker','update','--restart=no',v['Id']])
        for v in old:
            if v['State']['Running']:run(['docker','stop','-t','20',v['Id']])
        if data['native'].get('wapp_servidor') in ('evolution2_api','evolution_api'):
            native(data['db'],{'wapp_servidor':'','wapp_host':review['hardware']['address']+':'+review['port'],'wapp_login':'','wapp_pass':''})
        for n in NAMES:run(['docker','rename',n,n+'_reinstall_backup_'+stamp])
        for i,v in enumerate(data['extras']):run(['docker','rename',v['Id'],'evolution_v2_api_reinstall_backup_extra_'+stamp+'_'+str(i)])
        for i,source in enumerate(targets()):
            if source.exists():shutil.move(str(source),str(backup/('%02d-'%i+source.name)))
        PROJECT.mkdir(mode=0o700)
        fresh={'schema':1,'postgres':'evolution_v2_postgres_data_reinstall_'+stamp,'redis':'evolution_v2_redis_data_reinstall_'+stamp,'archive':str(backup)}
        atomic(PROJECT/STATE,fresh)
        # Keep a safe registration for retries and future clone comparisons.
        atomic(PROJECT/IDENTITY,dict(review['hardware'],registeredAt=int(time.time())))
        (backup/'INCOMPLETE').unlink();print('BACKUP PRIVADO: '+str(backup));print('Volumes antigos preservados; nova instalacao usara volumes exclusivos.')
    except Exception:
        print('Reinstalacao interrompida. Containers antigos nao serao reiniciados automaticamente. Backup: '+str(backup),file=sys.stderr);raise
    finally:guard.__exit__(None,None,None)

def main():
    if os.geteuid()!=0:raise ValueError('Execute como root.')
    os.umask(0o077)
    parser=argparse.ArgumentParser();group=parser.add_mutually_exclusive_group(required=True);group.add_argument('--identity-check',action='store_true');group.add_argument('--record-identity',action='store_true');group.add_argument('--plan',type=Path);group.add_argument('--apply',type=Path);args=parser.parse_args()
    if args.identity_check:return 42 if check_identity() else 0
    if args.record_identity:record_identity();return 0
    if args.plan:show_plan(args.plan);return 0
    if args.apply:apply(args.apply);return 0
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        print(str(e) if isinstance(e,ValueError) else 'Falha na reinstalacao. Dados antigos preservados; confira o backup privado.',file=sys.stderr);sys.exit(1)
