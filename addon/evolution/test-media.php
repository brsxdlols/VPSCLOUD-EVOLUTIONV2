<?php
if(!defined('VPSCLOUD_SERVER_TEST_MEDIA')){http_response_code(404);exit;}

function evolution_test_logo($root='/opt/mk-auth'){
 foreach(['logo.jpg','logo.png','logo.jpeg','logo.gif'] as $name){
  $path=$root.'/mkfiles/'.$name;$real=realpath($path);$base=realpath($root.'/mkfiles');
  if(!$real||!$base||strpos($real,$base.DIRECTORY_SEPARATOR)!==0||!is_file($real)||filesize($real)>2*1024*1024)continue;
  $info=@getimagesize($real);$mime=$info['mime']??'';
  if(!$info||!in_array($mime,['image/jpeg','image/png','image/gif'],true)||$info[0]*$info[1]>8000000)continue;
  return ['path'=>$real,'mime'=>$mime,'width'=>$info[0],'height'=>$info[1],'bytes'=>file_get_contents($real)];
 }
 throw new RuntimeException('Logo do provedor indisponivel. Cadastre a logo no MK-AUTH antes deste teste.');
}
function evolution_test_pdf_text($text){return iconv('UTF-8','Windows-1252//TRANSLIT',(string)$text);}
function evolution_test_billing_pdf($provider,$logo){
 require_once __DIR__.'/vendor/fpdf/fpdf.php';
 $pdf=new VpsCloudTestFPDF('P','mm','A4');$pdf->SetMargins(18,18,18);$pdf->SetAutoPageBreak(false);$pdf->AddPage();
 $pdf->SetTitle('Cobranca de teste - sem valor para pagamento',true);$pdf->SetAuthor($provider,true);
 $pdf->SetFillColor(32,156,238);$pdf->Rect(0,0,210,5,'F');
 $w=min(48,22*$logo['width']/$logo['height']);$h=$w*$logo['height']/$logo['width'];$pdf->Image($logo['path'],18,18,$w,$h);
 $pdf->SetTextColor(24,51,71);$pdf->SetFont('Helvetica','B',14);$pdf->SetXY(77,19);$pdf->MultiCell(115,7,evolution_test_pdf_text($provider),0,'R');
 $pdf->SetFont('Helvetica','',9);$pdf->SetXY(77,39);$pdf->Cell(115,6,evolution_test_pdf_text('Demonstração do envio pelo WhatsApp'),0,0,'R');
 $pdf->SetFillColor(255,241,209);$pdf->SetTextColor(123,77,0);$pdf->SetFont('Helvetica','B',12);$pdf->SetXY(18,57);$pdf->Cell(174,13,evolution_test_pdf_text('TESTE - SEM VALOR PARA PAGAMENTO'),0,0,'C',true);
 $pdf->SetTextColor(24,51,71);$pdf->SetFont('Helvetica','B',22);$pdf->SetXY(18,83);$pdf->Cell(174,10,evolution_test_pdf_text('Cobrança de teste'));
 $pdf->SetFont('Helvetica','',10);$pdf->SetTextColor(83,106,121);$pdf->SetXY(18,98);$pdf->Cell(174,7,evolution_test_pdf_text('Dados fictícios. Nenhum título real foi gerado.'));
 $rows=[['Cliente','Cliente de exemplo'],['Documento','TESTE-ENVIO'],['Emissão',date('d/m/Y')],['Referência','Simulação de envio de cobrança em PDF']];$y=116;
 foreach($rows as $row){$pdf->SetDrawColor(220,230,236);$pdf->Line(18,$y+15,192,$y+15);$pdf->SetFont('Helvetica','',10);$pdf->SetTextColor(83,106,121);$pdf->SetXY(18,$y);$pdf->Cell(47,9,evolution_test_pdf_text($row[0]));$pdf->SetTextColor(24,51,71);$pdf->SetFont('Helvetica','B',10);$pdf->Cell(127,9,evolution_test_pdf_text($row[1]));$y+=19;}
 $pdf->SetFillColor(234,246,252);$pdf->Rect(18,197,174,24,'F');$pdf->SetXY(24,204);$pdf->SetFont('Helvetica','',11);$pdf->Cell(100,10,evolution_test_pdf_text('Valor demonstrativo'));$pdf->SetFont('Helvetica','B',19);$pdf->Cell(56,10,'R$ 100,00',0,0,'R');
 $pdf->SetDrawColor(220,230,236);$pdf->Rect(18,234,174,30);$pdf->SetFont('Helvetica','B',11);$pdf->SetXY(24,240);$pdf->Cell(162,7,evolution_test_pdf_text('PAGAMENTO NÃO DISPONÍVEL'));$pdf->SetFont('Helvetica','',9);$pdf->SetXY(24,249);$pdf->MultiCell(162,5,evolution_test_pdf_text('Este documento não contém boleto registrado, PIX ou código de barras para pagamento. Não pagar.'),0,'L');
 $pdf->SetTextColor(100,119,131);$pdf->SetFont('Helvetica','',8);$pdf->SetXY(18,277);$pdf->Cell(174,5,evolution_test_pdf_text('Gerado exclusivamente para validar o envio de PDF pelo MK-AUTH / Evolution.'),0,0,'C');
 return $pdf->Output('S');
}
function evolution_server_test_payload($kind,$phone,$provider='Provedor',$root='/opt/mk-auth'){
 if($kind==='text')return ['route'=>'sendText','payload'=>['number'=>$phone,'text'=>'Teste de envio do servidor WhatsApp do MK-AUTH. Mensagem de teste sem boleto, foto ou dados de clientes.']];
 if(!in_array($kind,['image','billing_pdf'],true))throw new RuntimeException('Tipo de teste invalido.');
 $provider=preg_replace('/[\x00-\x1f\x7f]/u',' ',trim((string)$provider));if(!$provider)$provider='Provedor';
 if(preg_match('/^.{1,80}/us',$provider,$m))$provider=$m[0];
 $logo=evolution_test_logo($root);
 if($kind==='image')return ['route'=>'sendMedia','payload'=>['number'=>$phone,'mediatype'=>'image','mimetype'=>$logo['mime'],'fileName'=>'logo-provedor.'.($logo['mime']==='image/jpeg'?'jpg':($logo['mime']==='image/png'?'png':'gif')),'media'=>base64_encode($logo['bytes']),'caption'=>'TESTE DE IMAGEM - Logo de '.$provider.'. Envio de teste sem dados de clientes.']];
 $pdf=evolution_test_billing_pdf($provider,$logo);
 return ['route'=>'sendMedia','payload'=>['number'=>$phone,'mediatype'=>'document','mimetype'=>'application/pdf','fileName'=>'cobranca-teste-sem-valor.pdf','media'=>base64_encode($pdf),'caption'=>'TESTE - SEM VALOR PARA PAGAMENTO. Cobrança fictícia de '.$provider.' para validar o envio de PDF. Nenhum título real foi gerado.']];
}

function evolution_server_test_messages($kind,$phone,$provider='Provedor',$root='/opt/mk-auth'){
 $document=evolution_server_test_payload($kind,$phone,$provider,$root);
 if($kind!=='billing_pdf')return [$document];
 $image=evolution_server_test_payload('image',$phone,$provider,$root);
 $image['payload']['caption']="*TESTE - SEM VALOR PARA PAGAMENTO*\n\n*Cobrança de demonstração*\nOlá, Cliente de exemplo! Segue uma cobrança fictícia no valor de *R$ 100,00*.\nO PDF de teste será enviado em seguida, em uma mensagem separada.\n\nNenhum pagamento deve ser realizado. Nenhum título real foi gerado.\n\nMensagem de teste do servidor WhatsApp do MK-AUTH.";
 return [$image,$document];
}
