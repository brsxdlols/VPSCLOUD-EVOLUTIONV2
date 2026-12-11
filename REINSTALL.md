# Reinstalar o conjunto Evolution

Um unico instalador identifica o estado: V1 identificada e retirada com backup antes de instalar V2; sem Evolution, faz instalacao nova; com V2, apresenta Atualizar, Reinstalar tudo ou Cancelar. Atualizar preserva os pareamentos quando a API ja esta atualizada.

Para reinstalar API/Manager, PostgreSQL, Redis, monitor, addon web e Recibo Evolution do zero:

```sh
curl -fsSL --retry 3 -H 'Cache-Control: no-cache' \
  https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/main/install-7070-replace-v1.sh \
  -o /root/install-evolution-v2-7070.sh &&
sh /root/install-evolution-v2-7070.sh
```

Na V2 existente, escolha **2 — Reinstalar todo o conjunto Evolution**. O instalador valida o conjunto local, apresenta o plano, prepara as imagens e pede para digitar **REINSTALAR**. Enter cancela sem parar os containers atuais. Nao use esse modo na origem se deseja preservar a conexao dela.

Ao confirmar:

- Os containers antigos e eventuais rollbacks gerenciados ficam parados, sem reinicio automatico.
- Os volumes antigos permanecem preservados. A instalacao usa nomes de volumes novos e exclusivos, sem reaproveitar o banco ou o cache anteriores.
- A configuracao anterior, addons e dados privados ficam em `/opt/vpscloud-evolution-reinstall-backups/` com acesso restrito a root.
- A configuracao nativa WhatsApp Evolution e desativada; instancia/chave sao removidas desse cadastro. Os demais dados do MK-AUTH (clientes, titulos, pagamentos, planos, RADIUS e outros addons) sao preservados.
- Nenhum logout ou revogacao do pareamento antigo e enviado ao WhatsApp. A nova instalacao precisa criar uma instancia Baileys e conectar o celular correto por QR Code.
- Recebimentos automaticos comecam desativados; configure e ative somente depois de testar.

O backup fica fora da instalacao ativa. Nao inicie os containers antigos em rede enquanto eles contiverem pareamentos copiados. Em caso de falha, eles ficam parados; o instalador nao retorna automaticamente a uma sessao duplicada.

## Identidade de clones

Depois de uma instalacao/atualizacao bem-sucedida, o instalador registra hashes do UUID da VM e do MAC. Na proxima execucao, mudanca desses identificadores apresenta a opcao de reinstalacao e exige confirmacao. Trocar somente IP nao provoca reinstalacao.

Essa verificacao ocorre ao executar o instalador: nao e um reset automatico no primeiro boot. Instalacoes antigas sem referencia nao podem ser classificadas com certeza; nelas, escolha Reinstalar no menu se forem clones. Para automacao, o mesmo instalador aceita `EVOLUTION_MODE=reinstall` e ainda exige confirmacao; `EVOLUTION_MODE=update` executa somente atualizacao. Se o hipervisor copiar tambem UUID e MAC, a comparacao nao distingue a copia. Nunca exclui dados apenas porque um identificador mudou.

Layouts Docker, volumes compartilhados, bancos remotos ou conexao nativa nao reconhecida exigem revisao; a preparacao e bloqueada antes de parar os containers.
