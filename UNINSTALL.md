# Desinstalar Evolution V1/V2

Execute o instalador principal normalmente, escolha **3** e confira o inventario.
A remocao exige digitar **DESINSTALAR TUDO**. Enter cancela.

Remove os containers padrao V1/V2 identificados, inclusive copias paradas da V2,
volumes exclusivos, sessoes, Manager, monitor, addons Evolution/Recibo e backups
locais criados pelo instalador. Backups apagados nao poderao ser restaurados.
Imagens compartilhadas com outros containers sao preservadas.

Desativa o gateway Evolution nativo e remove os atalhos e agendamentos conhecidos.
Clientes, titulos, pagamentos, tabelas e contas do banco MK-AUTH e demais addons
sao preservados. Nenhum logout ou revogacao e enviado ao WhatsApp da origem.

Volumes, pastas ou redes compartilhados bloqueiam a operacao. Layouts personalizados
exigem revisao de propriedade; nao ha prune global de Docker.
Para acessar diretamente esse modo: EVOLUTION_MODE=uninstall sh /root/install-evolution-v2-7070.sh.
