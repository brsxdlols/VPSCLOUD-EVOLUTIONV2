<?php
define('VPSCLOUD_SERVER_TEST_MEDIA',true);require __DIR__.'/../addon/evolution/test-media.php';
function check($ok,$name){if(!$ok)throw new RuntimeException($name);echo "PASS $name\n";}
$root=sys_get_temp_dir().'/server-test-media-'.bin2hex(random_bytes(6));mkdir($root.'/mkfiles',0700,true);
file_put_contents($root.'/mkfiles/logo.png',base64_decode('iVBORw0KGgoAAAANSUhEUgAAAAgAAAAECAIAAAA8r+mnAAAAFElEQVR4nGNUmPOOARtgwipKlgQApDoBspdnycoAAAAASUVORK5CYII='));
try {
 $text=evolution_server_test_payload('text','5511999999999','CI',$root);check($text['route']==='sendText'&&isset($text['payload']['text']),'existing text route');
 $image=evolution_server_test_payload('image','5511999999999','CI',$root);check($image['route']==='sendMedia'&&$image['payload']['mediatype']==='image'&&base64_decode($image['payload']['media'])===file_get_contents($root.'/mkfiles/logo.png'),'provider logo image');
 $document=evolution_server_test_payload('billing_pdf','5511999999999','CI PROVIDER',$root);$payload=$document['payload'];$pdf=base64_decode($payload['media']);
 check($document['route']==='sendMedia'&&$payload['mediatype']==='document'&&$payload['mimetype']==='application/pdf','document send route');
 check(strpos($pdf,'%PDF-')===0&&strpos($pdf,'/Subtype /Image')!==false&&preg_match_all('~/Type /Page\b~',$pdf)===1,'one page PDF with embedded logo');
 check(strpos($payload['caption'],'SEM VALOR PARA PAGAMENTO')!==false,'explicit fictitious caption');
 try{evolution_server_test_payload('arbitrary','5511999999999','CI',$root);check(false,'reject invalid type');}catch(RuntimeException $e){check(true,'reject invalid type');}
 unlink($root.'/mkfiles/logo.png');
 try{evolution_server_test_payload('billing_pdf','5511999999999','CI',$root);check(false,'missing logo fails before send');}catch(RuntimeException $e){check(true,'missing logo fails before send');}
} finally {if(is_file($root.'/mkfiles/logo.png'))unlink($root.'/mkfiles/logo.png');rmdir($root.'/mkfiles');rmdir($root);}
