#!/bin/sh
set -eu
umask 077
[ "$(id -u)" = 0 ] || exit 1
PROJECT=/opt/vpscloud-evolution-v2
[ -d "$PROJECT" ] || exit 1
STAGE=$(mktemp -d "$PROJECT/.recibo-download.XXXXXX")
# Retain staging on failure for supervised diagnosis; never remove backups.
mkdir -p "$STAGE/addon/Recibo_Evolution" "$PROJECT/monitor"
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/evolution-install-recibo.py" -o "$STAGE/evolution-install-recibo.py"
printf '%s  %s\n' '76b334d9b5aefb67b1da68e1c037e4d0f54813fb285e3cac9a8e9fa021c740f6' "$STAGE/evolution-install-recibo.py" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/86082ad88c4a718c8ddd36c1cd366089767dbebd/addon/setup.php" -o "$STAGE/addon/setup.php"
printf '%s  %s\n' 'cf23d1d975c9d69abef4872d25cd7a0e9c1e2242f9a8544e1d076f6d180e668f' "$STAGE/addon/setup.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/Recibo_Evolution/agendar_limpeza.php" -o "$STAGE/addon/Recibo_Evolution/agendar_limpeza.php"
printf '%s  %s\n' '642f2c08dcc6ddf57e107a05e2eaf6bd77fcb1c15d7fef7df59950e07ba2f3ce' "$STAGE/addon/Recibo_Evolution/agendar_limpeza.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/bb8a81b7e230b476845032e96364edb7c6779f03/addon/Recibo_Evolution/api.php" -o "$STAGE/addon/Recibo_Evolution/api.php"
printf '%s  %s\n' '65abcabd9ac44226b3b1d9c5865d13a3e675cdc1aa6a4612ac7080490c7ca519' "$STAGE/addon/Recibo_Evolution/api.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/bb8a81b7e230b476845032e96364edb7c6779f03/addon/Recibo_Evolution/common.php" -o "$STAGE/addon/Recibo_Evolution/common.php"
printf '%s  %s\n' '2832900ed4b58f7b9c3133bcec8a8911ac2dee1b44420ef10e161361508f1bc0' "$STAGE/addon/Recibo_Evolution/common.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/Recibo_Evolution/enviozap.php" -o "$STAGE/addon/Recibo_Evolution/enviozap.php"
printf '%s  %s\n' 'bd19256f8e0c9a3a6075ab9c0ef4be8b3fcabd6511cb9a5d9408628561970a0a' "$STAGE/addon/Recibo_Evolution/enviozap.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/bb8a81b7e230b476845032e96364edb7c6779f03/addon/Recibo_Evolution/index.php" -o "$STAGE/addon/Recibo_Evolution/index.php"
printf '%s  %s\n' '684c3bad2809be0f203b41e08e2cd690367ea3248750c35cd3d086bb1925bdbd' "$STAGE/addon/Recibo_Evolution/index.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/Recibo_Evolution/limpar_log.php" -o "$STAGE/addon/Recibo_Evolution/limpar_log.php"
printf '%s  %s\n' '15cc4ad7e1ae6c5a2b403e25ed0f50a5d61644329de91276b9cc67aae18c2987' "$STAGE/addon/Recibo_Evolution/limpar_log.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/Recibo_Evolution/limpar_tabela.php" -o "$STAGE/addon/Recibo_Evolution/limpar_tabela.php"
printf '%s  %s\n' '71656928de7d3cf62fe1a0bad75d0d498124ddadd31a1ed764521207d714c108' "$STAGE/addon/Recibo_Evolution/limpar_tabela.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/Recibo_Evolution/manifest.json" -o "$STAGE/addon/Recibo_Evolution/manifest.json"
printf '%s  %s\n' 'f371891c303e2ef628f69ae79684d88bbb202cd2a25d1f20282486368bab6828' "$STAGE/addon/Recibo_Evolution/manifest.json" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/Recibo_Evolution/obterLimpeza.php" -o "$STAGE/addon/Recibo_Evolution/obterLimpeza.php"
printf '%s  %s\n' '6a4a55842b0ec941aa5c8b067271063351f388846b33d86ae0fd86d1ee3cabd5' "$STAGE/addon/Recibo_Evolution/obterLimpeza.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/evolution-log-policy.sh" -o "$STAGE/evolution-log-policy.sh"
printf '%s  %s\n' '7b3888377a98bbd14a0d5b8718c78edba67c27acf9dab165ebbaf96910d8a9d1' "$STAGE/evolution-log-policy.sh" | sha256sum -c - >/dev/null
mv -f "$STAGE/evolution-log-policy.sh" "$PROJECT/monitor/evolution-log-policy.sh"
sh "$PROJECT/monitor/evolution-log-policy.sh"
python3 "$STAGE/evolution-install-recibo.py"
rm -f "$STAGE/evolution-install-recibo.py"
rm -f "$STAGE/addon/setup.php"
rm -f "$STAGE/addon/Recibo_Evolution/agendar_limpeza.php"
rm -f "$STAGE/addon/Recibo_Evolution/api.php"
rm -f "$STAGE/addon/Recibo_Evolution/common.php"
rm -f "$STAGE/addon/Recibo_Evolution/enviozap.php"
rm -f "$STAGE/addon/Recibo_Evolution/index.php"
rm -f "$STAGE/addon/Recibo_Evolution/limpar_log.php"
rm -f "$STAGE/addon/Recibo_Evolution/limpar_tabela.php"
rm -f "$STAGE/addon/Recibo_Evolution/manifest.json"
rm -f "$STAGE/addon/Recibo_Evolution/obterLimpeza.php"
rmdir "$STAGE/addon/Recibo_Evolution" "$STAGE/addon" "$STAGE"
