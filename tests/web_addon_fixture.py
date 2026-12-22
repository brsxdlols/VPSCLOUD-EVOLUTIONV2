"""Disposable CI VM only. No customer DB, phone, Telegram token or real login."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
def run(*args):return subprocess.check_output(list(args),stderr=subprocess.STDOUT,universal_newlines=True,timeout=240).strip()
def main():
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('VPSCLOUD_CI_WEB_TEST')!='1' or os.geteuid()!=0:raise ValueError('Disposable GitHub Actions runner required.')
    if Path('/opt/mk-auth').exists() or run('docker','ps','-aq'):raise ValueError('Runner not empty; nothing changed.')
    spec=importlib.util.spec_from_file_location('web',ROOT/'evolution-install-web-addon.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
    target=Path('/var/www/html/admin/addons/evolution');target.mkdir(parents=True)
    data=Path('/opt/mk-auth/dados/evolution');data.mkdir(parents=True)
    native=Path('/opt/mk-auth');(native/'include').mkdir();(native/'include/addons.inc.hhvm').write_text("<?php session_name('ci_native_session');session_start();")
    (native/'admin').symlink_to('/var/www/html/admin')
    secret='ab'*32;(data/'bridge.json').write_text(json.dumps({'secret':secret}));os.chmod(str(data/'bridge.json'),0o644)
    shutil.copyfile(str(ROOT/'addon/evolution/index.php'),str(target/'index.php'))
    (target/'addons.class.php').write_text("<?php session_name('ci_native_session');session_start();")
    (target/'login-fixture.php').write_text("<?php session_name('ci_native_session');session_start();$_SESSION['MKA_Logado']=1;$_SESSION['MKA_Usuario']='ci-admin';header('Location: /admin/addons/evolution/');")
    (native/'include/conexao.php').write_text("<?php define('CONHOSTNAME','127.0.0.1:3307');define('CONUSERNAME','root');define('CONPASSWRD','ci-db-only');define('CONDATABASE','mkradius');")
    (target.parents[1]/'config.php').write_text("<?php $conn=new mysqli('127.0.0.1','root','ci-db-only','mkradius',3307);")
    receipt=target.parent/'Recibo_Evolution';receipt.mkdir()
    for name in ['index.php','common.php']:shutil.copyfile(str(ROOT/'addon/Recibo_Evolution'/name),str(receipt/name))
    (receipt/'addons.class.php').write_text("<?php session_name('ci_native_session');session_start();")
    receipt_data=native/'dados/Recibo_Evolution';receipt_data.mkdir()
    (receipt_data/'database.php').write_text("<?php return ['host'=>'127.0.0.1:3307','user'=>'root','password'=>'ci-db-only','name'=>'mkradius'];")
    original_receipt=json.dumps({'api_url':'http://127.0.0.1:7070','instance':'KEEP_RECEIPT','token':'KEEP_RECEIPT_TOKEN','provider':'CI Provider','template':'KEEP_TEMPLATE','receipts_enabled':False,'enabled':False,'interval':5})
    (receipt_data/'settings.json').write_text(original_receipt)
    for name in ['topo.php','baixo.php']:(target.parents[1]/name).write_text('')
    (target.parents[1]/'topo.php').write_text('<nav id="ci-native-menu"><button type="button" id="ci-options">Opcoes</button><div id="ci-options-items" hidden></div></nav>')
    (target.parents[1]/'menu.js.hhvm').write_text("document.getElementById('ci-options-items').innerHTML='<a href=\"/admin/conf_zap_serv.hhvm\">Servidor WhatsApp</a>';document.getElementById('ci-options').onclick=function(){document.getElementById('ci-options-items').hidden=false;};")
    for name in ['estilos/mk-auth.css','scripts/jquery.js','scripts/mk-auth.js']:
        file=target.parents[1]/name;file.parent.mkdir(exist_ok=True);file.write_text('')
    (target.parents[1]/'menu-fixture.php').write_text('<!doctype html><html><head><title>Delayed native menu</title></head><body><a id="content-link" href="/admin/addons/evolution/">Keep content link</a><script>setTimeout(function(){var nav=document.createElement(\'nav\');nav.innerHTML=\'<div class="navbar-dropdown" id="menu_provedor"><a href="/admin/addons/evolution/">Old shortcut</a></div><div class="navbar-dropdown" id="menu_opcoes"><a href="/admin/other-addon/">Other addon</a></div>\';document.body.appendChild(nav);},150);throw new Error(\'CI deliberate unrelated addon failure\');</script></body></html>')
    script=w.menu('', '172.16.30.25:7070');(target.parent/'addon.js').write_text(script)
    (target.parents[1]/'conf_zap_serv.hhvm').write_text('''<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><form><input name="instancia" value="OTHER_GATEWAY"><input name="instancia_token" value="OTHER_TOKEN"><input name="wapp_host"><input name="wapp_login" value="KEEP_INSTANCE"><input name="wapp_pass" type="password" value="KEEP_TOKEN"><select name="wapp_servidor"><option value="">Outro</option><option value="evolution2_api">Evolution2 API</option></select></form><script>if(location.search.includes('legacy=1')){const o=document.querySelector('option[value=evolution2_api]');o.value='evolution_api';o.textContent='Evolution API';}if(location.search.includes('existing=1'))document.querySelector('[name=wapp_host]').value='192.168.99.10:8080';</script><script src="/admin/addons/addon.js"></script>''')
    folder=Path('/opt/vpscloud-evolution-v2/monitor');folder.mkdir(parents=True);os.chmod(str(folder),0o755)
    for name in ['monitor-hook.cjs','monitor.html','mkauth-bridge.cjs','manual-title-media.cjs']:shutil.copyfile(str(ROOT/name),str(folder/name))
    shutil.copyfile(str(ROOT/'tests/fixtures/title-form.html'),str(target.parents[1]/'send_titulo.hhvm'))
    shutil.copyfile(str(ROOT/'tests/fixtures/title-submit.php'),str(target.parents[1]/'ci-title-submit.php'))
    (folder/'bridge-secret.json').write_text(json.dumps({'secret':secret}))
    Path('/etc/apache2/conf-enabled/ci-native-html.conf').write_text('AddType text/html .hhvm\n<Files "menu.js.hhvm">\nForceType application/javascript\n</Files>\n')
    run('a2enmod','proxy','proxy_http','proxy_wstunnel','rewrite','filter','substitute','headers','expires');conf=Path('/etc/apache2/conf-available/vpscloud-evolution-addon.conf');conf.write_text(w.apache('7070'));run('a2enconf','vpscloud-evolution-addon');run('apache2ctl','-t');run('service','apache2','restart')
    image=os.environ.get('VPSCLOUD_CI_IMAGE','evoapicloud/evolution-api@sha256:1bd8afc4a6cf48822e6cf02469aeae7bd35a12a6b616eacd1291926307f4d339')
    fake="""const e=require('express'),c=require('crypto'),a=e();a.use(e.json());a.get('/',(r,s)=>s.json({version:'2.3.7'}));a.get('/instance/fetchInstances',(r,s)=>{if(r.headers.apikey!=='ci-only-global-key')return s.status(401).end();s.json([{id:'ci-fixture',name:'CI_ONLY_NO_PHONE',integration:'WHATSAPP-BAILEYS',connectionStatus:'close',token:'ci-instance-token',_count:{Message:0,Contact:0,Chat:0}}])});a.get('/instance/connectionState/:instance',(r,s)=>s.json({instance:{state:'open'}}));a.post('/message/sendText/:instance',(r,s)=>s.json({key:{id:'ci-test-message'},status:'PENDING',kind:'text',body:r.body}));a.post('/message/sendMedia/:instance',(r,s)=>s.json({key:{id:'ci-media-test'},kind:r.body.mediatype,body:r.body}));a.use((r,s)=>s.json({}));const server=a.listen(8080,'0.0.0.0');server.on('upgrade',(r,s)=>{if(!r.__vpscloudBridge||!r.url.startsWith('/socket.io/'))return s.destroy();const accept=c.createHash('sha1').update(r.headers['sec-websocket-key']+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64');s.write('HTTP/1.1 101 Switching Protocols\\r\\nUpgrade: websocket\\r\\nConnection: Upgrade\\r\\nSec-WebSocket-Accept: '+accept+'\\r\\n\\r\\n');s.on('data',()=>s.destroy())})"""
    name='evolution_v2_api'
    db_name='evolution_ci_native_auth'
    try:
        run('docker','run','-d','--name',db_name,'-p','127.0.0.1:3307:3306','-e','MARIADB_ROOT_PASSWORD=ci-db-only','-e','MARIADB_DATABASE=mkradius','mariadb:10.11')
        for attempt in range(60):
            try:
                run('php','-r',"$d=new mysqli('127.0.0.1','root','ci-db-only','mkradius',3307);if($d->connect_errno)exit(1);");break
            except subprocess.CalledProcessError:time.sleep(1)
        else:raise ValueError('Disposable native-auth database did not start.')
        run('php','-r',"$d=new mysqli('127.0.0.1','root','ci-db-only','mkradius',3307);$d->query('CREATE TABLE sis_acesso(login VARCHAR(255) PRIMARY KEY,sha VARCHAR(255),ativo VARCHAR(3))');$s=$d->prepare('INSERT INTO sis_acesso VALUES(?,?,?)');$u='ci-admin';$h=password_hash(hash('sha256','ci-native-password'),PASSWORD_BCRYPT);$a='sim';$s->bind_param('sss',$u,$h,$a);$s->execute();")
        run('docker','run','-d','--name',name,'--network','bridge','-p','127.0.0.1:7070:8080','-v',str(folder)+':/bridge','-e','NODE_PATH=/evolution/node_modules','-e','AUTHENTICATION_API_KEY=ci-only-global-key','--entrypoint','node',image,'-r','/bridge/monitor-hook.cjs','-e',fake)
        time.sleep(3)
        print(run('php',str(ROOT/'tests/receipt_upgrade_fixture.php')),flush=True)
        print(run('php',str(ROOT/'tests/receipt_replay_fixture.php')),flush=True)
        run('php','-r',"$d=new mysqli('127.0.0.1','root','ci-db-only','mkradius',3307);$d->query('CREATE TABLE sis_opcao(nome VARCHAR(100),valor VARCHAR(255))');$d->query(\"INSERT INTO sis_opcao VALUES ('wapp_servidor','evolution_api'),('libzap','/opt/mk-auth/libs/ZAP/evolution2.php'),('wapp_host','172.16.30.25:7070'),('wapp_login','CI_ONLY_NO_PHONE'),('wapp_pass','ci-instance-token')\");")
        (Path('/opt/mk-auth/mkfiles')).mkdir(exist_ok=True)
        (Path('/opt/mk-auth/mkfiles/logo.png')).write_bytes(__import__('base64').b64decode('iVBORw0KGgoAAAANSUhEUgAAAAgAAAAECAIAAAA8r+mnAAAAFElEQVR4nGNUmPOOARtgwipKlgQApDoBspdnycoAAAAASUVORK5CYII='))
        run('php','-r',"$d=new mysqli('127.0.0.1','root','ci-db-only','mkradius',3307);$d->query('CREATE TABLE sis_provedor(nome VARCHAR(100))');$d->query(\"INSERT INTO sis_provedor VALUES ('CI PROVIDER')\");")
        actual_run=w.run
        def fixture_run(*args):
            if args==('python3','/usr/local/sbin/evolution-web-update.py','--install'):
                spec=importlib.util.spec_from_file_location('ci_updater',ROOT/'evolution-web-update.py');up=importlib.util.module_from_spec(spec);spec.loader.exec_module(up)
                with patch.object(up,'CRON',folder/'updater-cron-fixture'):up.install()
                up.atomic(up.ROOT/'status.json',{'phase':'available','message':'CI update available','latest_sha':'a'*40,'latest_installer_sha256':'d'*64})
                return ''
            if args[:3]==('ip','-j','route'):return '[{"prefsrc":"172.16.30.25"}]'
            if args==('docker','inspect','evolution_v2_api'):
                info=json.loads(actual_run(*args));info[0]['HostConfig']['PortBindings']['8080/tcp'][0]['HostIp']='0.0.0.0';return json.dumps(info)
            return actual_run(*args)
        with patch.object(w,'run',side_effect=fixture_run):w.main()
        assert target.stat().st_mode&0o777==0o755
        run('node',str(ROOT/'tests/web_addon_browser.cjs'))
        pending=list(Path('/var/lib/vpscloud-evolution-update/requests').glob('*.json'));assert len(pending)==1
        queued=json.loads(pending[0].read_text());assert queued['action']=='update' and queued['sha']=='a'*40 and set(queued)=={'id','action','actor','created_at','sha'}
        print('PASS native password/CSRF only queues a fixed update request; no update executed',flush=True)
        assert (receipt_data/'settings.json').read_text()==original_receipt,'Instance selection must not save or enable receipts'
        print('PASS Apache + PHP native-session entry point + pinned Manager browser integration')
    except Exception as error:
        print(str(error))
        if isinstance(error,subprocess.CalledProcessError):print(error.output)
        try:print(run('docker','logs','--tail','80',name))
        except Exception:pass
        for file in ['/var/log/apache2/error.log','/var/log/apache2/access.log']:
            try:print(Path(file).read_text()[-6000:])
            except Exception:pass
        raise
    finally:
        try:run('docker','rm','-f',name)
        except Exception:pass
        try:run('docker','rm','-f',db_name)
        except Exception:pass
if __name__=='__main__':main()
