<?php
// VPSCloud receipt integration. PHP 7.1 compatible. No schema changes on HTTP.
define('RECIBO_DATA', getenv('RECIBO_DATA_DIR') ?: '/opt/mk-auth/dados/Recibo_Evolution');
function recibo_auth() {
    if (session_status() !== PHP_SESSION_ACTIVE) { session_name('mka'); session_start(); }
    if (empty($_SESSION['mka_logado']) && empty($_SESSION['MKA_Logado'])) {
        recibo_json(array('error'=>'Sessao expirada ou acesso negado. Entre novamente pelo MK-AUTH e atualize a pagina.'),401);
    }
    if (empty($_SESSION['recibo_csrf'])) $_SESSION['recibo_csrf'] = bin2hex(random_bytes(24));
}
function recibo_post() {
    recibo_auth();
    if ($_SERVER['REQUEST_METHOD'] !== 'POST' || !hash_equals($_SESSION['recibo_csrf'], isset($_POST['csrf']) ? $_POST['csrf'] : '')) {
        recibo_json(array('error'=>'Requisicao invalida. Atualize a pagina.'),403);
    }
}
function recibo_json($value, $status = 200) { http_response_code($status); header('Content-Type: application/json; charset=utf-8'); echo json_encode($value, JSON_UNESCAPED_UNICODE); exit; }
function recibo_defaults() {
    return array('api_url'=>'http://127.0.0.1:7070','instance'=>'MKAUTH','token'=>'','provider'=>'Seu provedor','receipts_enabled'=>false,'enabled'=>false,'interval'=>5,'retention_days'=>0,
        'template'=>"💵 *CONFIRMAÇÃO DE PAGAMENTO*\n\n👤 *Cliente*: {cliente}\n📄 *ID do pagamento*: {id_pagamento}\n📑 *CPF/CNPJ*: {cpf_cnpj}\n✅ *Pagamento recebido em*: {data_pagamento}\n📅 *Vencimento*: {data_vencimento}\n💰 *Valor da fatura*: R$ {valor}\n💸 *Valor pago*: R$ {valor_pago}\n👤 *Recebido por*: {coletor}\n💳 *Forma de pagamento*: {forma_pagamento}\n\n*Atenciosamente, {provedor}* 🤝\n_Mensagem gerada automaticamente pelo sistema._");
}
function recibo_native_connection($items) {
    if (($items['wapp_servidor'] ?? '')!=='evolution2_api' && !(($items['wapp_servidor'] ?? '')==='evolution_api' && ($items['libzap'] ?? '')==='/opt/mk-auth/libs/ZAP/evolution2.php')) throw new Exception('O servidor WhatsApp do MK-AUTH deve estar configurado como Evolution2 API.');
    $url=trim($items['wapp_host'] ?? '');if(strpos($url,'://')===false)$url='http://'.$url;
    $u=parse_url($url);$instance=trim($items['wapp_login'] ?? '');$token=trim($items['wapp_pass'] ?? '');
    if(!$u || empty($u['host']) || !in_array($u['scheme'] ?? '',array('http','https'),true) || isset($u['user']) || isset($u['pass']) || preg_match('/[\r\n]/',$url.$token) || !$instance || strlen($instance)>100 || !$token)throw new Exception('Servidor WhatsApp incompleto ou invalido no MK-AUTH.');
    return array('api_url'=>rtrim($url,'/'),'instance'=>$instance,'token'=>$token);
}
function recibo_settings() {
    $p=RECIBO_DATA.'/settings.json'; $s=is_file($p)?json_decode(file_get_contents($p),true):array();
    $stored=is_array($s)?$s:array();$out=array_merge(recibo_defaults(),$stored);
    // Preserve the effective old automatic state while consolidating both controls.
    $on=array_key_exists('receipts_enabled',$stored)?(bool)$stored['receipts_enabled']:(bool)($stored['enabled'] ?? false);
    if(array_key_exists('enabled',$stored))$on=$on && (bool)$stored['enabled'];
    $out['receipts_enabled']=$on;$out['enabled']=$on;return $out;
}
function recibo_save($settings) {
    $p=RECIBO_DATA.'/settings.json'; $tmp=$p.'.'.bin2hex(random_bytes(6)).'.tmp';
    $raw=json_encode($settings, JSON_UNESCAPED_UNICODE|JSON_PRETTY_PRINT);
    if (file_put_contents($tmp,$raw,LOCK_EX)===false) throw new Exception('Nao foi possivel gravar as configuracoes.');
    chmod($tmp,0660); if (!rename($tmp,$p)) { unlink($tmp); throw new Exception('Falha ao salvar configuracoes.'); }
}
function recibo_db() {
    $path=RECIBO_DATA.'/database.php'; if (!is_file($path)) throw new Exception('Addon ainda nao instalado. Execute o instalador.');
    $c=include($path); mysqli_report(MYSQLI_REPORT_OFF); $db=mysqli_init();
    $db->options(MYSQLI_OPT_CONNECT_TIMEOUT,3);
    if (!@$db->real_connect($c['host'],$c['user'],$c['password'],$c['name'])) throw new Exception('Banco indisponivel. Verifique o servico.');
    $db->set_charset('utf8mb4'); return $db;
}
function recibo_log($id, $event) {
    $line=date('Y-m-d H:i:s').' id='.(int)$id.' '.preg_replace('/[^a-zA-Z0-9_:= .-]/','',substr($event,0,200))."\n";
    $p=RECIBO_DATA.'/log_pagamentos.txt';$new=!file_exists($p);file_put_contents($p,$line,FILE_APPEND|LOCK_EX);if($new)@chmod($p,0660);
}
function recibo_tail($file, $bytes=65536) {
    if (!is_file($file)) return 'Ainda sem registros de execucao.';
    $f=fopen($file,'rb'); if (!$f) return 'Log indisponivel.';
    $size=filesize($file); if ($size>$bytes) { fseek($f,-$bytes,SEEK_END); fgets($f); }
    $text=stream_get_contents($f,$bytes); fclose($f); return $text;
}
function recibo_phone($value) {
    $n=preg_replace('/\D/','',$value); if (strlen($n)===10 || strlen($n)===11) $n='55'.$n;
    return preg_match('/^[1-9][0-9]{11,14}$/',$n)?$n:'';
}
function recibo_render($template, $values) {
    $out=array(); foreach($values as $key=>$value) $out['{'.$key.'}']=(string)$value;
    return strtr($template,$out);
}
function recibo_values($row,$s) {
    $doc=preg_replace('/\D/','',$row['cpf_cnpj']);
    if (strlen($doc)===11) $doc=preg_replace('/(\d{3})(\d{3})(\d{3})(\d{2})/','$1.$2.$3-$4',$doc);
    elseif (strlen($doc)===14) $doc=preg_replace('/(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})/','$1.$2.$3/$4-$5',$doc);
    return array('cliente'=>$row['nome'],'cpf_cnpj'=>$doc,'id_pagamento'=>$row['id'],
        'data_pagamento'=>date('d/m/Y',strtotime($row['datapag'])),'data_vencimento'=>date('d/m/Y',strtotime($row['datavenc'])),
        'valor'=>number_format($row['valor'],2,',','.'),'valor_pago'=>number_format($row['valorpag'],2,',','.'),
        'coletor'=>$row['coletor'],'forma_pagamento'=>$row['formapag'],'provedor'=>$s['provider']);
}
function recibo_http($s,$path,$payload=null) {
    $ch=curl_init(rtrim($s['api_url'],'/').$path);
    curl_setopt_array($ch,array(CURLOPT_RETURNTRANSFER=>true,CURLOPT_CONNECTTIMEOUT=>3,CURLOPT_TIMEOUT=>8,
        CURLOPT_FOLLOWLOCATION=>false,CURLOPT_HTTPHEADER=>array('Content-Type: application/json','apikey: '.$s['token'])));
    if ($payload!==null) { curl_setopt($ch,CURLOPT_POST,true); curl_setopt($ch,CURLOPT_POSTFIELDS,json_encode($payload,JSON_UNESCAPED_UNICODE)); }
    $body=curl_exec($ch); $code=(int)curl_getinfo($ch,CURLINFO_HTTP_CODE); $error=curl_errno($ch); curl_close($ch);
    return array('http'=>$code,'error'=>$error,'body'=>json_decode($body?:'',true));
}
function recibo_outcome($r) {
    if (!$r['error'] && in_array($r['http'],array(200,201),true) && !empty($r['body']['key']['id'])) return 1;
    if (!$r['error'] && $r['http']>=400 && $r['http']<500 && $r['http']!==408) return 3;
    return 2; // Timeout/ambiguous acceptance: require operator review, never resend automatically.
}
function recibo_discard_where($scope) {
    if(!in_array($scope,array('all','before_today'),true))throw new Exception('Opcao de descarte invalida.');
    return 'envio=0'.($scope==='before_today'?' AND (datapag < CURDATE() OR datapag IS NULL)':'');
}
function recibo_simulate_discard($db,$scope) {
    $q=$db->query('SELECT COUNT(*) AS total FROM brl_pago WHERE '.recibo_discard_where($scope));
    if(!$q)throw new Exception('Fila indisponivel.');
    return (int)$q->fetch_assoc()['total'];
}
function recibo_candidate_where($retroDays=0,$id=0) {
    $retroDays=(int)$retroDays;$id=(int)$id;
    if($retroDays===0)return 'p.envio=0 AND p.datapag >= CURDATE() AND p.datapag < CURDATE()+INTERVAL 1 DAY';
    if($retroDays<1 || $retroDays>3 || $id<1)throw new Exception('Selecione um recibo retroativo de 1 a 3 dias.');
    return 'p.envio IN (0,4) AND p.datapag >= CURDATE()-INTERVAL '.$retroDays.' DAY AND p.datapag < CURDATE() AND p.id='.$id;
}
function recibo_retro_list($db,$days) {
    $days=(int)$days;if($days<1||$days>3)throw new Exception('Escolha 1, 2 ou 3 dias anteriores.');
    $q=$db->query('SELECT id,datapag,valorpag FROM brl_pago WHERE envio IN (0,4) AND datapag >= CURDATE()-INTERVAL '.$days.' DAY AND datapag < CURDATE() ORDER BY datapag DESC,id DESC LIMIT 100');
    if(!$q)throw new Exception('Fila indisponivel.');$rows=array();while($r=$q->fetch_assoc())$rows[]=$r;return $rows;
}
function recibo_simulate_next($db) {
    $q=$db->query("SELECT p.id,c.nome,c.celular,c.zap,c.cli_ativado FROM brl_pago p LEFT JOIN sis_cliente c ON c.login=p.login WHERE ".recibo_candidate_where()." ORDER BY p.id LIMIT 1");
    if(!$q)throw new Exception('Fila indisponivel.');$row=$q->fetch_assoc();
    if(!$row)return 'Simulacao: nenhum recibo pendente do dia atual. Anteriores nao entram no envio normal. Nada foi alterado ou enviado.';
    $eligible=recibo_phone($row['celular']?:'') && $row['zap']!=='nao' && $row['cli_ativado']!=='n' && $row['nome'];
    return 'Simulacao: proximo ID '.(int)$row['id'].($eligible?' esta apto pela verificacao de contato.':' seria ignorado por contato/preferencia.').' Nenhum envio, alteracao de fila ou chamada ao WhatsApp. A conexao nao foi testada.';
}
function recibo_test_message($s) {
    $sample=array('cliente'=>'Cliente de exemplo','cpf_cnpj'=>'000.000.000-00','id_pagamento'=>'TESTE','data_pagamento'=>date('d/m/Y'),'data_vencimento'=>date('d/m/Y'),'valor'=>'100,00','valor_pago'=>'100,00','coletor'=>'Teste','forma_pagamento'=>'PIX','provedor'=>$s['provider']);
    return "*TESTE — SEM VALOR DE RECIBO*\nDados ficticios.\n\n".recibo_render($s['template'],$sample);
}
function recibo_discard_pending($db,$scope='all') {
    $where=recibo_discard_where($scope);
    $lock=$db->query("SELECT GET_LOCK('vpscloud_recibo_evolution',0) AS acquired");
    if(!$lock || (int)$lock->fetch_assoc()['acquired']!==1) throw new Exception('Ha um envio em andamento. Aguarde e tente novamente.');
    try {
        if(is_file(RECIBO_DATA.'/replay-24h.json') && !unlink(RECIBO_DATA.'/replay-24h.json'))throw new Exception('Nao foi possivel cancelar a recuperacao.');
        if(!$db->query('UPDATE brl_pago SET envio=4 WHERE '.$where)) throw new Exception('Nao foi possivel descartar os pendentes.');
        return $db->affected_rows;
    } finally { $db->query("SELECT RELEASE_LOCK('vpscloud_recibo_evolution')"); }
}
function recibo_replay24_snapshot($db) {
    $q=$db->query("SELECT UNIX_TIMESTAMP(NOW()) AS until_time");if(!$q)throw new Exception('Fila indisponivel.');
    $until=(int)$q->fetch_assoc()['until_time'];$from=$until-86400;
    $q=$db->query("SELECT id FROM brl_pago WHERE envio IN (0,3,4) AND datapag >= FROM_UNIXTIME($from) AND datapag <= FROM_UNIXTIME($until) ORDER BY id LIMIT 1001");
    if(!$q)throw new Exception('Fila indisponivel.');$ids=array();while($row=$q->fetch_assoc())$ids[]=(int)$row['id'];
    if(count($ids)>1000)throw new Exception('Mais de 1000 recibos no periodo; revise a fila antes de recuperar.');
    return array('from'=>$from,'until'=>$until,'ids'=>$ids);
}
function recibo_replay24_where($job) {
    $ids=array_values(array_filter(array_map('intval',$job['ids'] ?? array()),function($id){return $id>0;}));
    $from=(int)($job['from'] ?? 0);$until=(int)($job['until'] ?? 0);
    if(!$from || $until-$from!==86400 || count($ids)>1000)throw new Exception('Recuperacao invalida. Limpe a fila para cancelar.');
    return 'p.envio IN (0,3,4) AND p.datapag >= FROM_UNIXTIME('.$from.') AND p.datapag <= FROM_UNIXTIME('.$until.') AND p.id IN ('.($ids?implode(',',$ids):'0').')';
}
function recibo_replay24_write($job) {
    $path=RECIBO_DATA.'/replay-24h.json';
    if(!$job['ids']){if(is_file($path) && !unlink($path))throw new Exception('Nao foi possivel concluir a recuperacao.');return;}
    $temp=$path.'.tmp';if(file_put_contents($temp,json_encode($job),LOCK_EX)===false)throw new Exception('Nao foi possivel salvar a recuperacao.');
    @chmod($temp,0660);if(!rename($temp,$path))throw new Exception('Nao foi possivel salvar a recuperacao.');
}
function recibo_replay24_start($db,$job) {
    recibo_replay24_where($job);
    $lock=$db->query("SELECT GET_LOCK('vpscloud_recibo_evolution',0) AS acquired");
    if(!$lock || (int)$lock->fetch_assoc()['acquired']!==1)throw new Exception('Ha um envio em andamento. Tente novamente.');
    try {
        if(is_file(RECIBO_DATA.'/replay-24h.json'))throw new Exception('Ja existe uma recuperacao em andamento.');
        if(!$job['ids'])return 0;
        recibo_replay24_write($job);return count($job['ids']);
    }finally{$db->query("SELECT RELEASE_LOCK('vpscloud_recibo_evolution')");}
}
function recibo_run($db,$manual=false,$limit=1,$retroDays=0,$targetId=0) {
    if($retroDays && !$manual)throw new Exception('Retroativo exige envio manual individual.');
    $where=recibo_candidate_where($retroDays,$targetId);
    $s=recibo_settings(); if(empty($s['receipts_enabled']))return array('status'=>'paused','sent'=>0,'message'=>'Envios de comprovantes desativados no controle principal. Nenhuma mensagem enviada.');
    if (!$manual && !$s['enabled']) return array('status'=>'paused','message'=>'Envio automatico desativado.','sent'=>0);
    if (empty($s['token']) || empty($s['api_url']) || empty($s['instance'])) throw new Exception('Configure a API e a instancia primeiro.');
    $lock=$db->query("SELECT GET_LOCK('vpscloud_recibo_evolution',0) AS acquired");
    if (!$lock || (int)$lock->fetch_assoc()['acquired']!==1) return array('status'=>'busy','message'=>'Outra execucao ja esta em andamento.','sent'=>0);
    try {
        $last=RECIBO_DATA.'/last-run';
        if (!$manual && is_file($last) && time()-(int)file_get_contents($last)<max(1,(int)$s['interval'])*60) return array('status'=>'waiting','sent'=>0,'message'=>'Aguardando intervalo.');
        file_put_contents($last,(string)time(),LOCK_EX); @chmod($last,0660);
        $health=recibo_http($s,'/instance/connectionState/'.rawurlencode($s['instance']));
        if ($health['http']!==200 || empty($health['body']['instance']['state']) || $health['body']['instance']['state']!=='open') {
            recibo_log(0,'PAUSED_INSTANCE_NOT_OPEN'); return array('status'=>'paused','sent'=>0,'message'=>'Instancia desconectada ou API indisponivel. Nenhum recibo enviado.');
        }
        $job=null;$jobPath=RECIBO_DATA.'/replay-24h.json';
        if(!$retroDays && is_file($jobPath)){$job=json_decode(file_get_contents($jobPath),true);if(!is_array($job))throw new Exception('Recuperacao invalida.');$where=recibo_replay24_where($job);}
        // Resume only today's payments. Keep historical records, never release a backlog.
        if(!$retroDays && $job===null){
            if(!$db->query('UPDATE brl_pago SET envio=4 WHERE '.recibo_discard_where('before_today')))throw new Exception('Nao foi possivel proteger a retomada. Nenhum envio executado.');
            if($db->affected_rows)recibo_log(0,'EXPIRED_OLDER_PENDING COUNT='.$db->affected_rows);
        }
        $limit=1;
        $sql="SELECT p.*, c.nome, c.celular, c.cpf_cnpj, c.zap, c.cli_ativado FROM brl_pago p LEFT JOIN sis_cliente c ON c.login=p.login WHERE ".$where." ORDER BY p.id LIMIT ".$limit;
        $rows=$db->query($sql); if (!$rows) throw new Exception('Fila indisponivel. Verifique a instalacao.');
        $start=time();$sent=0;$review=0;$failed=0;
        while ($row=$rows->fetch_assoc()) {
            if (time()-$start>=40) break;
            $id=(int)$row['id'];
            if($job!==null){$job['ids']=array_values(array_diff($job['ids'],array($id)));recibo_replay24_write($job);}
            $phone=recibo_phone($row['celular']?:'');
            if (!$phone || $row['zap']==='nao' || $row['cli_ativado']==='n' || !$row['nome']) {
                $db->query("UPDATE brl_pago SET envio=3 WHERE id=$id AND ".str_replace('p.','',$where));recibo_log($id,'SKIPPED_CONTACT_OR_PREFERENCE');$failed++;continue;
            }
            // Persist the claim before the HTTP request. A crash cannot cause blind retry.
            if (!$db->query("UPDATE brl_pago SET envio=2 WHERE id=$id AND ".str_replace('p.','',$where)) || $db->affected_rows!==1) continue;
            $message=recibo_render($s['template'],recibo_values($row,$s));
            $r=recibo_http($s,'/message/sendText/'.rawurlencode($s['instance']),array('number'=>$phone,'text'=>$message));
            $status=recibo_outcome($r);$messageId=$status===1?(string)$r['body']['key']['id']:'';
            $q=$db->prepare('INSERT INTO vpscloud_recibo_delivery(queue_id,status,http_code,message_id,updated_at) VALUES(?,?,?,?,NOW()) ON DUPLICATE KEY UPDATE status=VALUES(status),http_code=VALUES(http_code),message_id=VALUES(message_id),updated_at=NOW()');
            if ($q) { $q->bind_param('iiis',$id,$status,$r['http'],$messageId);$q->execute();$q->close(); }
            if (!$db->query("UPDATE brl_pago SET envio=$status WHERE id=$id AND envio=2")) { recibo_log($id,'REVIEW_DATABASE_UPDATE');$review++;continue; }
            recibo_log($id,'STATUS='.$status.' HTTP='.$r['http'].' CURL='.$r['error']);
            if ($status===1) $sent++; elseif ($status===2) $review++; else $failed++;
        }
        if($job!==null && $rows->num_rows===0)recibo_replay24_write(array('ids'=>array()));
        return array('status'=>'done','sent'=>$sent,'review'=>$review,'failed'=>$failed,'message'=>"Aceitos pela API: $sent. Revisao: $review. Falhas: $failed. Confirme a entrega no destinatario.");
    } finally { $db->query("SELECT RELEASE_LOCK('vpscloud_recibo_evolution')"); }
}
