#!/usr/bin/env python3
"""Same-origin MK-AUTH entry point. Apache relays only to the fixed local API."""
from pathlib import Path
import hashlib
import ipaddress
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
import tempfile
import urllib.request
import urllib.error

ROOT=Path('/opt/mk-auth')
PROJECT=Path('/opt/vpscloud-evolution-v2')
PACKAGE=Path(__file__).resolve().parent/'addon/evolution'
CONF=Path('/etc/apache2/conf-available/vpscloud-evolution-addon.conf')

def run(*args):
    return subprocess.check_output(list(args),stderr=subprocess.DEVNULL,universal_newlines=True).strip()

def address(info,route):
    binding=next((x for x in (info['HostConfig'].get('PortBindings') or {}).get('8080/tcp',[]) if x.get('HostIp','0.0.0.0') in ('','0.0.0.0','127.0.0.1')),{})
    port=binding.get('HostPort')
    if not port or not port.isdigit() or not 1<=int(port)<=65535:raise ValueError('Porta local da API nao reconhecida.')
    if binding.get('HostIp')=='127.0.0.1':return '127.0.0.1:'+port,port
    source=next((x.get('prefsrc') or x.get('src') for x in route if x.get('prefsrc') or x.get('src')),None)
    ip=ipaddress.ip_address(source or '')
    if ip.version!=4 or ip.is_loopback or ip.is_unspecified or ip.is_multicast:raise ValueError('IP IPv4 do servidor nao identificado.')
    return str(ip)+':'+port,port

def menu(source,host):
    # Migrate the existing receipt shortcut as well during web-addon-only updates.
    receipt=r'/\* VPSCLOUD-RECIBO-BEGIN \*/.*?/\* VPSCLOUD-RECIBO-END \*/'
    def migrate(match):
        block=match[0]
        old=r"[ \t]*if\(typeof add_menu\.(?:financeiro|provedor|opcoes)==='function'\)add_menu\.(?:financeiro|provedor|opcoes)\(item\);\n?"
        block=re.sub(old,'',block)
        return block.replace('})();'," if(typeof add_menu.opcoes==='function')add_menu.opcoes(item);\n})();")
    source=re.sub(receipt,migrate,source,flags=re.S)
    block=(PACKAGE/'native-menu.js').read_text(encoding='utf8').replace('__EVOLUTION_NATIVE_ADDRESS__',json.dumps(host))
    pattern=r'/\* VPSCLOUD-EVOLUTION-BEGIN \*/.*?/\* VPSCLOUD-EVOLUTION-END \*/\n?'
    return re.sub(pattern,lambda _:block,source,flags=re.S) if '/* VPSCLOUD-EVOLUTION-BEGIN */' in source else source.rstrip()+'\n'+block

def menu_version():
    return hashlib.sha256((PACKAGE/'menu-recovery.js').read_bytes()).hexdigest()[:12]

def apache(port):
    base='/admin/addons/evolution/app/'
    return '''# Managed by VPSCloud Evolution. Fixed loopback upstream; ticket checked by API hook.
<Location "/admin/addons/evolution/">
    ProxyPreserveHost On
</Location>
ProxyPass "/admin/addons/evolution/ws/" "ws://127.0.0.1:PORTBASE" connectiontimeout=3 timeout=60
ProxyPassReverse "/admin/addons/evolution/ws/" "ws://127.0.0.1:PORTBASE"
ProxyPass "BASE" "http://127.0.0.1:PORTBASE" connectiontimeout=3 timeout=60
ProxyPassReverse "BASE" "http://127.0.0.1:PORTBASE"
<LocationMatch "^/admin/(?!addons/evolution/app/)">
    AddOutputFilterByType SUBSTITUTE text/html
    SubstituteMaxLineLength 2m
    Substitute "s|</head>|<script src='/admin/addons/evolution/menu-recovery.js?v=MENU_VERSION' defer></script></head>|ni"
</LocationMatch>
<LocationMatch "^/admin/(?:addons/addon[^/]*[.]js|addons/evolution/menu-recovery[.]js|menu[.]js[.]hhvm)$">
    ExpiresActive Off
    Header set Cache-Control "no-cache, max-age=0, must-revalidate"
    Header unset Expires
</LocationMatch>
<LocationMatch "^/admin/send_titulo\\.hhvm$">
    AddOutputFilterByType SUBSTITUTE text/html
    SubstituteMaxLineLength 2m
    Substitute "s|</body>|<script src='/admin/addons/evolution/title-photo.js'></script></body>|ni"
</LocationMatch>
'''.replace('PORT',port).replace('BASE',base).replace('MENU_VERSION',menu_version())

def patch_native_transport(path,backup):
    # Native MK-AUTH emits PHP jobs; encode the instance path before generating them.
    if not path.exists():return 'absent'
    if path.is_symlink() or not path.is_file():raise ValueError('Adaptador nativo inesperado; arquivo preservado.')
    source=path.read_bytes()
    if b'$wapp_login = rawurlencode(rawurldecode((string)$this->wapp_login));' in source:return 'already-patched'
    pattern=rb'\$wapp_login\s*=\s*(?:\$this->wapp_login|rawurlencode\(\(string\)\$this->wapp_login\))\s*;'
    if len(re.findall(pattern,source))!=1 or any(route not in source for route in [b'/message/sendText/{$wapp_login}',b'/message/sendMedia/{$wapp_login}']):
        print('INFO: adaptador nativo nao reconhecido; montagem de URL nao alterada.')
        return 'unrecognized'
    updated=re.sub(pattern,b'$wapp_login = rawurlencode(rawurldecode((string)$this->wapp_login));',source,count=1)
    backup.mkdir(parents=True,exist_ok=True)
    saved=backup/'native-evolution2-before.php';saved.write_bytes(source);os.chmod(str(saved),0o600)
    stat=path.stat();fd,name=tempfile.mkstemp(prefix='.evolution2-url-',suffix='.php',dir=str(path.parent));candidate=Path(name)
    try:
        with os.fdopen(fd,'wb') as stream:stream.write(updated)
        subprocess.check_output(['php','-l',str(candidate)],stderr=subprocess.DEVNULL)
        os.chmod(str(candidate),stat.st_mode&0o777);os.chown(str(candidate),stat.st_uid,stat.st_gid)
        os.replace(str(candidate),str(path))
    finally:
        if candidate.exists():candidate.unlink()
    print('Adaptador nativo: nome da instancia codificado nas URLs de texto e anexos. Backup: '+str(saved))
    return 'patched'

def normalize_native_identifier(backup):
    code='<?php\ntry {\n if(!is_file(\'/opt/mk-auth/include/conexao.php\')){echo json_encode([\'status\'=>\'unsupported-db\']);exit;}\n ob_start();include \'/opt/mk-auth/include/conexao.php\';ob_end_clean();\n foreach([\'CONHOSTNAME\',\'CONUSERNAME\',\'CONPASSWRD\',\'CONDATABASE\'] as $k)if(!defined($k)){echo json_encode([\'status\'=>\'unsupported-db\']);exit;}\n $db=new mysqli(CONHOSTNAME,CONUSERNAME,CONPASSWRD,CONDATABASE);if($db->connect_errno)throw new RuntimeException();\n $q=$db->query("SELECT nome,valor FROM sis_opcao WHERE nome IN (\'wapp_host\',\'wapp_login\',\'wapp_servidor\',\'libzap\')");if(!$q)throw new RuntimeException();$s=[];while($r=$q->fetch_assoc())$s[$r[\'nome\']]=$r[\'valor\'];\n $cfg=json_decode(file_get_contents(\'/opt/mk-auth/dados/evolution/bridge.json\'),true);$host=trim($s[\'wapp_host\']??\'\');$url=parse_url(strpos($host,\'://\')===false?\'http://\'.$host:$host);$installed=parse_url(\'http://\'.$cfg[\'address\']);\n $v2=($s[\'wapp_servidor\']??\'\')===\'evolution2_api\'||(($s[\'wapp_servidor\']??\'\')===\'evolution_api\'&&($s[\'libzap\']??\'\')===\'/opt/mk-auth/libs/ZAP/evolution2.php\');\n if(!$v2||!$url||($url[\'scheme\']??\'\')!==\'http\'||!in_array($url[\'host\']??\'\',[\'127.0.0.1\',\'localhost\',$installed[\'host\']],true)||($url[\'port\']??80)!==$cfg[\'port\']||!in_array($url[\'path\']??\'\',[\'\',\'/\'],true)||isset($url[\'user\'])||isset($url[\'pass\'])||empty($s[\'wapp_login\'])){echo json_encode([\'status\'=>\'not-local-v2\']);exit;}\n $ch=curl_init(\'http://127.0.0.1:\'.$cfg[\'port\'].\'/instance/fetchInstances\');curl_setopt_array($ch,[CURLOPT_RETURNTRANSFER=>true,CURLOPT_PROXY=>\'\',CURLOPT_CONNECTTIMEOUT=>3,CURLOPT_TIMEOUT=>15,CURLOPT_HTTPHEADER=>[\'apikey: \'.$cfg[\'api_key\']]]);$raw=curl_exec($ch);$http=curl_getinfo($ch,CURLINFO_HTTP_CODE);curl_close($ch);$rows=json_decode($raw,true);if($http!==200||!is_array($rows))throw new RuntimeException();\n $current=$s[\'wapp_login\'];$names=[];foreach($rows as $row)if(is_string($row[\'name\']??null))$names[]=$row[\'name\'];\n $actual=in_array($current,$names,true)?$current:(in_array(rawurldecode($current),$names,true)?rawurldecode($current):null);\n if($actual===null){echo json_encode([\'status\'=>\'instance-not-found\']);exit;}\n $canonical=rawurlencode($actual);if($canonical===$current){echo json_encode([\'status\'=>\'current\']);exit;}\n $backup=getenv(\'VPSCLOUD_NATIVE_IDENTIFIER_BACKUP\');if(!$backup||file_put_contents($backup,json_encode([\'wapp_login\'=>$current]))===false)throw new RuntimeException();chmod($backup,0600);\n $q=$db->prepare("UPDATE sis_opcao SET valor=? WHERE nome=\'wapp_login\' AND valor=? LIMIT 1");if(!$q)throw new RuntimeException();$q->bind_param(\'ss\',$canonical,$current);if(!$q->execute()||$q->affected_rows!==1)throw new RuntimeException();$q->close();echo json_encode([\'status\'=>\'changed\']);\n} catch(Throwable $e){fwrite(STDERR,"Falha ao preparar identificador nativo.\\n");exit(1);}\n'
    result=subprocess.check_output(['php'],input=code.encode('utf8'),stderr=subprocess.DEVNULL,env=dict(os.environ,VPSCLOUD_NATIVE_IDENTIFIER_BACKUP=str(backup/'native-instance-before.json')))
    state=json.loads(result.decode('utf8'))
    print('Compatibilidade do identificador nativo: '+state.get('status','unknown'))
    return state

def main():
    import grp
    if os.geteuid()!=0:raise ValueError('Execute como root.')
    os.umask(0o077)
    target=ROOT/'admin/addons/evolution';data=ROOT/'dados/evolution';monitor=PROJECT/'monitor'
    if not (ROOT/'include/addons.inc.hhvm').is_file() or not (ROOT/'admin/addons/addon.js').is_file():raise ValueError('MK-AUTH nao reconhecido.')
    if not Path('/etc/apache2/apache2.conf').is_file() or not shutil.which('apache2ctl') or not shutil.which('a2enconf'):raise ValueError('Proxy automatico requer Apache2. Configure o proxy equivalente no servidor web utilizado.')
    if not (monitor/'mkauth-bridge.cjs').is_file():raise ValueError('Instale primeiro os auxiliares atualizados do monitor.')
    run('php','-l',str(PACKAGE/'index.php'))
    run('php','-l',str(PACKAGE/'reauth.php'))
    run('php','-l',str(PACKAGE/'title-photo.php'))
    run('php','-l',str(PACKAGE/'server-test.php'))
    run('php','-l',str(PACKAGE/'test-media.php'))
    run('php','-l',str(PACKAGE/'vendor/fpdf/fpdf.php'))
    info=json.loads(run('docker','inspect','evolution_v2_api'))[0]
    host,port=address(info,json.loads(run('ip','-j','route','get','1.1.1.1')))
    try:
        urllib.request.urlopen('http://127.0.0.1:'+port+'/admin/addons/evolution/app/instance/fetchInstances',timeout=5)
        raise ValueError('Protecao do proxy ausente; atualize primeiro o monitor.')
    except urllib.error.HTTPError as e:
        if e.code!=401 or 'Entre novamente pelo addon Evolution' not in e.read().decode('utf8','replace'):raise ValueError('Auxiliar do proxy nao esta carregado. Atualize primeiro o monitor.')
    gid=grp.getgrnam('www-data').gr_gid
    backup=PROJECT/'backups'/('web-addon-'+time.strftime('%Y%m%d-%H%M%S')+'-'+str(os.getpid()))
    backup.mkdir(parents=True,mode=0o700)
    patch_native_transport(ROOT/'libs/ZAP/evolution2.php',backup)
    if target.exists():shutil.copytree(str(target),str(backup/'addon-before'),symlinks=True)
    menu_path=ROOT/'admin/addons/addon.js';shutil.copy2(str(menu_path),str(backup/'addon.js'))
    old_conf=CONF.read_bytes() if CONF.exists() else None
    if old_conf is not None:(backup/'apache-before.conf').write_bytes(old_conf)
    data.mkdir(parents=True,exist_ok=True);os.chown(str(data),0,gid);os.chmod(str(data),0o750)
    private=data/'bridge.json'
    saved=json.loads(private.read_text()) if private.exists() else {}
    secret=saved.get('secret') or secrets.token_hex(32)
    if not re.fullmatch('[a-f0-9]{64}',secret):raise ValueError('Segredo do addon invalido; restaure o backup.')
    if private.exists():shutil.copy2(str(private),str(backup/'bridge-before.json'))
    api_key=next((x.split('=',1)[1] for x in info['Config']['Env'] if x.startswith('AUTHENTICATION_API_KEY=')),'')
    if not api_key:raise ValueError('Chave da API local nao encontrada.')
    private.write_text(json.dumps({'secret':secret,'address':host,'port':int(port),'api_key':api_key}));os.chown(str(private),0,gid);os.chmod(str(private),0o640)
    normalize_native_identifier(backup)
    rate=data/'reauth';rate.mkdir(exist_ok=True);os.chown(str(rate),0,gid);os.chmod(str(rate),0o2770)
    bridge_secret=monitor/'bridge-secret.json';bridge_secret.write_text(json.dumps({'secret':secret}));os.chmod(str(bridge_secret),0o600)
    target.mkdir(parents=True,exist_ok=True)
    os.chown(str(target),0,gid);os.chmod(str(target),0o755)
    shutil.copyfile(str(PACKAGE/'index.php'),str(target/'index.php'));os.chmod(str(target/'index.php'),0o644)
    shutil.copyfile(str(PACKAGE/'reauth.php'),str(target/'reauth.php'));os.chmod(str(target/'reauth.php'),0o644)
    for name in ['title-photo.php','title-photo.js','menu-recovery.js','server-test.php','test-media.php','update.php']:
        shutil.copyfile(str(PACKAGE/name),str(target/name));os.chmod(str(target/name),0o644)
    for name in ['fpdf.php','license.txt','README.md','font/helvetica.php','font/helveticab.php']:
        destination=target/'vendor/fpdf'/name;destination.parent.mkdir(parents=True,exist_ok=True)
        for directory in [target/'vendor',target/'vendor/fpdf',destination.parent]:os.chmod(str(directory),0o755)
        shutil.copyfile(str(PACKAGE/'vendor/fpdf'/name),str(destination));os.chmod(str(destination),0o644)
    link=target/'addons.class.php'
    if not link.exists():link.symlink_to(ROOT/'include/addons.inc.hhvm')
    original=menu_path.read_text();temp=menu_path.with_suffix('.evolution-tmp')
    temp.write_text(menu(original,host));os.chmod(str(temp),menu_path.stat().st_mode&0o777);os.replace(str(temp),str(menu_path))
    try:
        run('a2enmod','proxy','proxy_http','proxy_wstunnel','filter','substitute','headers','expires')
        CONF.write_text(apache(port));os.chmod(str(CONF),0o644)
        run('a2enconf','vpscloud-evolution-addon')
        run('apache2ctl','-t')
        run('service','apache2','reload')
    except Exception:
        if old_conf is None:
            if CONF.exists():CONF.unlink()
            run('a2disconf','vpscloud-evolution-addon')
        else:CONF.write_bytes(old_conf)
        try:
            run('apache2ctl','-t');run('service','apache2','reload')
        except Exception:pass
        raise ValueError('Proxy nao foi ativado; configuracao Apache anterior preservada. Backup: '+str(backup))
    updater=PACKAGE.parent.parent/'evolution-web-update.py'
    if not updater.is_file():raise ValueError('Auxiliar de atualizacao ausente no pacote.')
    shutil.copyfile(str(updater),'/usr/local/sbin/evolution-web-update.py');os.chmod('/usr/local/sbin/evolution-web-update.py',0o700)
    run('python3','/usr/local/sbin/evolution-web-update.py','--install')
    print('Addon Evolution: /admin/addons/evolution/ ; monitor na aba Alertas Telegram.')
    print('Servidor WhatsApp sugerido: '+host+' (instancia e chave preservadas; grave no MK-AUTH). Backup: '+str(backup))

if __name__=='__main__':
    try:main()
    except Exception as e:
        print(str(e) if isinstance(e,ValueError) else 'Falha ao instalar addon Evolution; consulte o backup privado.',file=sys.stderr);sys.exit(1)
