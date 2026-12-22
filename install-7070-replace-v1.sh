#!/bin/sh
set -eu
umask 077

PROJECT_DIR="/opt/vpscloud-evolution-v2"
ENV_FILE="$PROJECT_DIR/evolution-v2.env"
MANAGER_DIR="$PROJECT_DIR/manager-dist"
BACKUP_ROOT="/root/evolution-v1-backups"

API_CONTAINER="evolution_v2_api"
PG_CONTAINER="evolution_v2_postgres"
REDIS_CONTAINER="evolution_v2_redis"
NETWORK="evolution_v2_net"
PG_VOLUME="evolution_v2_postgres_data"
REDIS_VOLUME="evolution_v2_redis_data"

API_IMAGE="evoapicloud/evolution-api@sha256:b2712c06caf333c7a7ade3bbbdd25f70c32abb74537ec75f786c24c99675deb3"
PG_IMAGE="postgres:15-alpine"
REDIS_IMAGE="redis:7.4-alpine"
API_PORT="${EVOLUTION_PORT:-7070}"
API_KEY=""
LOGO_URL="https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/8896d7497d34795fd65ce68ce452f985c287baaa/assets/evolution-logo-header.jpg"
OLD_LOGO_URL="https://evolution-api.com/files/evo/evolution-logo-white.svg"
OLD_LOGO_URL_ALT="https://evolution-api.com/files/evo/evolution-logo.svg"

if ! command -v docker >/dev/null 2>&1; then
  echo "ERRO: Docker nao encontrado."
  exit 1
fi

# Fail before any filesystem or Docker mutation in ambiguous environments.
if [ "${EVOLUTION_MODE:-apply}" = diagnose ]; then
  docker ps -a --format '{{.Names}} {{.Image}} {{.Status}}'
  docker volume ls --format '{{.Name}}'
  exit 0
fi
for dep in curl openssl sed awk grep find od sha256sum mktemp python3; do
  command -v "$dep" >/dev/null 2>&1 || { echo "ERRO: dependencia ausente: $dep"; exit 1; }
done
[ "$(id -u)" = 0 ] || { echo "ERRO: execute como root."; exit 1; }
EVOLUTION_INSTALLER_SHA256=$(sha256sum "$0" | awk '{print $1}')
export EVOLUTION_INSTALLER_SHA256
# REINSTALL-IDENTITY-BEGIN
REINSTALL_HELPER=/usr/local/sbin/evolution-reinstall.py
REINSTALL_HELPER_READY=0
ensure_reinstall_helper() {
  [ "$REINSTALL_HELPER_READY" != 1 ] || return 0
REINSTALL_STAGE=$(mktemp /usr/local/sbin/evolution-reinstall.tmp.XXXXXX)
if ! curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/79aa1ad9a71acf4fe6bd46e456693f2919199e73/evolution-reinstall.py" -o "$REINSTALL_STAGE" ||
   ! printf '%s  %s\n' 'a86badb9c558940c908cc908b9d35a780becba701751cf5441f83a881ca10217' "$REINSTALL_STAGE" | sha256sum -c - >/dev/null 2>&1; then
  rm -f "$REINSTALL_STAGE"; echo 'ERRO: auxiliar de reinstalacao nao validou; nenhum container foi alterado.'; exit 1
fi
chmod 700 "$REINSTALL_STAGE"; mv -f "$REINSTALL_STAGE" "$REINSTALL_HELPER"
  REINSTALL_HELPER_READY=1
}
REINSTALL_REQUESTED=0
UNINSTALL_REQUESTED=0
[ "${EVOLUTION_MODE:-apply}" != uninstall ] || UNINSTALL_REQUESTED=1
[ "${EVOLUTION_MODE:-apply}" != reinstall ] || REINSTALL_REQUESTED=1
if [ "$UNINSTALL_REQUESTED" = 0 ] && [ -f "$PROJECT_DIR/installation-identity.json" ]; then
  if [ ! -f "$REINSTALL_HELPER" ]; then echo 'ERRO: referencia de identidade presente, mas auxiliar ausente. Revise antes de continuar.'; exit 1; fi
  if python3 "$REINSTALL_HELPER" --identity-check; then :; else
    IDENTITY_STATUS=$?
    if [ "$IDENTITY_STATUS" = 42 ]; then
      case "${EVOLUTION_MODE:-apply}" in
        update|web-addon) echo 'ERRO: identidade diferente. Este modo nao reinstala nem reutiliza sessoes copiadas; execute o comando normal para revisar.'; exit 42 ;;
        *) REINSTALL_REQUESTED=1 ;;
      esac
    else exit "$IDENTITY_STATUS"; fi
  fi
fi
# REINSTALL-IDENTITY-END
# DOCKER-PREFLIGHT-BEGIN
python3 - <<'DOCKER_PREFLIGHT'
import os, subprocess, sys, time
from pathlib import Path
def run(args,timeout=8):
    try:return subprocess.run(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=timeout).returncode
    except (OSError,subprocess.TimeoutExpired):return 124
def ready():return run(['docker','info','--format','{{.ServerVersion}}'])==0
if ready():raise SystemExit(0)
if os.environ.get('DOCKER_HOST','') not in ('','unix:///var/run/docker.sock') or os.environ.get('DOCKER_CONTEXT','default') not in ('','default'):
    sys.exit('ERRO: Docker remoto/contexto personalizado indisponivel. Confira a conexao; nenhum servico local foi alterado.')
process=run(['pgrep','-x','dockerd'])
if process==1:
    if Path('/run/systemd/system').is_dir():command=['systemctl','start','docker']
    elif Path('/etc/init.d/docker').is_file():command=['/etc/init.d/docker','start']
    else:sys.exit('ERRO: Docker parado e servico nao identificado. Inicie o Docker e execute novamente.')
    print('Docker parado. Iniciando o servico...',flush=True)
    run(command,timeout=45)
elif process!=0:sys.exit('ERRO: nao foi possivel verificar o processo Docker. Nenhuma instalacao iniciada.')
else:print('Docker em execucao, aguardando resposta do daemon...',flush=True)
for attempt in range(6):
    if ready():
        print('Docker disponivel. Continuando instalacao.')
        raise SystemExit(0)
    if attempt<5:time.sleep(2)
sys.exit('ERRO: Docker continua indisponivel. Verifique o servico e /var/run/docker.sock. Instalacao interrompida antes de alterar containers ou solicitar a API Key.')
DOCKER_PREFLIGHT
# DOCKER-PREFLIGHT-END
case "$API_PORT" in ''|*[!0-9]*) echo "ERRO: porta invalida."; exit 1 ;; esac
[ "$API_PORT" -ge 1 ] && [ "$API_PORT" -le 65535 ] || exit 1
# V2-ACTION-MENU-BEGIN
# ANSI only for interactive terminals; logs and NO_COLOR remain plain text.
scenario_line() {
  if [ -t 1 ] && [ "${TERM:-dumb}" != dumb ] && [ -z "${NO_COLOR:-}" ]; then
    printf '\033[%sm%s\033[0m\n' "$1" "$2"
  else printf '%s\n' "$2"; fi
}
if docker container inspect "$API_CONTAINER" >/dev/null 2>&1; then
  scenario_line '1;36' 'CENARIO DETECTADO: Evolution V2 ja instalada.'
  if [ "$REINSTALL_REQUESTED" = 1 ]; then
    scenario_line '1;33' 'Reinstalacao solicitada ou identidade da maquina alterada. A confirmacao REINSTALAR sera exigida.'
  fi
elif docker container inspect evolution_api >/dev/null 2>&1; then
  scenario_line '1;33' 'CENARIO DETECTADO: Evolution V1 encontrada. Sera validada e substituida pela V2 com backup.'
else
  scenario_line '1;36' 'CENARIO DETECTADO: nenhuma API Evolution com nome padrao encontrada. Verificando se a instalacao nova e segura.'
fi
if [ "${EVOLUTION_MODE:-apply}" = apply ] && [ "$REINSTALL_REQUESTED" = 0 ] ; then
  echo 'Escolha a acao para o cenario detectado:'
  if docker container inspect "$API_CONTAINER" >/dev/null 2>&1; then
  scenario_line '32' '  1) Atualizar versao e componentes do instalador (preserva dados e sessoes quando ja atualizada)'
  scenario_line '1;33' '  2) Reinstalar todo o conjunto Evolution (bancos/configuracoes novos; novo QR necessario)'
  else
    scenario_line '32' '  1) Instalar Evolution V2 (migra a V1 identificada, quando presente)'
  fi
  scenario_line '1;31' '  3) Desinstalar completamente Evolution V1/V2, incluindo backups locais'
  echo '  0) Cancelar' 
  printf 'Opcao [1]: '
  V2_ACTION=''; read -r V2_ACTION || true
  case "${V2_ACTION:-1}" in
    1) echo 'Atualizacao selecionada.' ;;
    2) if docker container inspect "$API_CONTAINER" >/dev/null 2>&1; then REINSTALL_REQUESTED=1; else echo 'Opcao indisponivel sem V2.'; exit 1; fi ;;
    3) UNINSTALL_REQUESTED=1 ;;
    0) echo 'Cancelado. Instalacao atual preservada.'; exit 0 ;;
    *) echo 'Opcao invalida. Nenhuma alteracao aplicada.'; exit 1 ;;
  esac
fi
# V2-ACTION-MENU-END
LOCK_DIR=/run/lock/vpscloud-evolution-install.lock
mkdir "$LOCK_DIR" 2>/dev/null || { echo "ERRO: instalador em execucao ou lock pendente: $LOCK_DIR"; exit 1; }
trap 'rmdir "$LOCK_DIR" 2>/dev/null || true' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
# EXPLICIT-UNINSTALL-BEGIN
if [ "$UNINSTALL_REQUESTED" = 1 ]; then
  UNINSTALL_STAGE=$(mktemp -d /run/evolution-uninstall.XXXXXX)
  trap 'rm -f "$UNINSTALL_STAGE/evolution-uninstall.py" "$UNINSTALL_STAGE/evolution-reinstall.py" "$UNINSTALL_STAGE/evolution-retire-v1.py"; rmdir "$UNINSTALL_STAGE" 2>/dev/null || true; rmdir "$LOCK_DIR" 2>/dev/null || true' EXIT
  curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b10d5e60f296cfefd4904b0c0d6c5d075821fdbc/evolution-uninstall.py" -o "$UNINSTALL_STAGE/evolution-uninstall.py"
  printf '%s  %s\n' 'f77bbfa78cc5b1499ada6819813b2c6d004fa5a7a255d13f217165fa7ce59d68' "$UNINSTALL_STAGE/evolution-uninstall.py" | sha256sum -c - >/dev/null
  curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/79aa1ad9a71acf4fe6bd46e456693f2919199e73/evolution-reinstall.py" -o "$UNINSTALL_STAGE/evolution-reinstall.py"
  printf '%s  %s\n' 'a86badb9c558940c908cc908b9d35a780becba701751cf5441f83a881ca10217' "$UNINSTALL_STAGE/evolution-reinstall.py" | sha256sum -c - >/dev/null
  curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/2ac6b169a63bcec4ff31f06f841a3272f0400352/evolution-retire-v1.py" -o "$UNINSTALL_STAGE/evolution-retire-v1.py"
  printf '%s  %s\n' 'b69a87a4c1e56ccb08942949b43260eb5896277b9ca04f539f7e267d1b512b82' "$UNINSTALL_STAGE/evolution-retire-v1.py" | sha256sum -c - >/dev/null
  PYTHONDONTWRITEBYTECODE=1 python3 "$UNINSTALL_STAGE/evolution-uninstall.py" --apply
  exit 0
fi
# EXPLICIT-UNINSTALL-END
# EXPLICIT-REINSTALL-BEGIN
if [ "$REINSTALL_REQUESTED" = 1 ]; then
  ensure_reinstall_helper
  PLAN=$(mktemp /run/evolution-reinstall-plan.XXXXXX)
  python3 "$REINSTALL_HELPER" --plan "$PLAN" || { rm -f "$PLAN"; exit 1; }
  echo "Preparando imagens antes de parar a instalacao atual..."
  docker pull "$PG_IMAGE" >/dev/null
  docker pull "$REDIS_IMAGE" >/dev/null
  docker pull "$API_IMAGE" >/dev/null
  if [ "${EVOLUTION_CONFIRM_REINSTALL:-}" != REINSTALAR ]; then
    printf 'Para confirmar a reinstalacao completa da Evolution local, digite REINSTALAR (Enter cancela): '
    CONFIRM_REINSTALL=''; read -r CONFIRM_REINSTALL || true
    if [ "$CONFIRM_REINSTALL" != REINSTALAR ]; then rm -f "$PLAN"; echo 'Cancelado. Instalacao atual preservada.'; exit 0; fi
  fi
  EVOLUTION_CONFIRM_REINSTALL=REINSTALAR python3 "$REINSTALL_HELPER" --apply "$PLAN" || { rm -f "$PLAN"; exit 1; }
  rm -f "$PLAN"
fi
if [ -f "$PROJECT_DIR/fresh-volume-state.json" ]; then
  VOLUME_NAMES=$(python3 - "$PROJECT_DIR/fresh-volume-state.json" <<'FRESH_VOLUMES'
import json,re,sys
v=json.load(open(sys.argv[1]))
for key,prefix in [('postgres','evolution_v2_postgres_data_reinstall_'),('redis','evolution_v2_redis_data_reinstall_')]:
    value=v.get(key,'')
    if not re.fullmatch(re.escape(prefix)+r'[0-9]{8}-[0-9]{6}-[0-9a-f]{6}',value):sys.exit('Estado de volumes invalido; revisao manual necessaria.')
    print(value)
FRESH_VOLUMES
  )
  PG_VOLUME=$(printf '%s\n' "$VOLUME_NAMES" | sed -n '1p')
  REDIS_VOLUME=$(printf '%s\n' "$VOLUME_NAMES" | sed -n '2p')
fi
# EXPLICIT-REINSTALL-END
LEGACY_V1=0
if docker container inspect evolution_api >/dev/null 2>&1; then LEGACY_V1=1; fi
if ! docker container inspect "$API_CONTAINER" >/dev/null 2>&1; then
  for volume in "$PG_VOLUME" "$REDIS_VOLUME"; do
    if docker volume inspect "$volume" >/dev/null 2>&1; then
      echo "ERRO: volume preexistente sem API. Recuperacao supervisionada necessaria: $volume"
      exit 1
    fi
  done
  # Detect nonstandard names without assuming that unknown data can be reused.
  if [ "$LEGACY_V1" = 0 ] && docker ps -a --format '{{.Names}} {{.Image}}' | grep -vE '^evolution_v2_(api|redis|postgres)_reinstall_backup_' | grep -qi evolution; then
    echo "ERRO: Evolution com nomes diferentes. Inventarie a instalacao antes de continuar."
    exit 1
  fi
fi

mkdir -p "$PROJECT_DIR" "$BACKUP_ROOT"
chmod 700 "$PROJECT_DIR" "$BACKUP_ROOT"

retire_legacy_v1() {
  [ "$LEGACY_V1" = 1 ] || return 0
  V1_HELPER=$(mktemp "$PROJECT_DIR/.retire-v1.XXXXXX")
  curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/e4095778b39b55d7224e38029d3dafddb6c044f3/evolution-retire-v1.py" -o "$V1_HELPER"
  printf '%s  %s\n' 'b69a87a4c1e56ccb08942949b43260eb5896277b9ca04f539f7e267d1b512b82' "$V1_HELPER" | sha256sum -c - >/dev/null
  python3 "$V1_HELPER"
  rm -f "$V1_HELPER"
  LEGACY_V1=0
}
install_daily_cleanup() {
  # Maintenance is opt-in and confined to the installer-owned log.
  # Never fetch or execute legacy cleanup.sh from a mutable branch.
  if [ "${EVOLUTION_INSTALL_CLEANUP:-0}" != 1 ]; then
    echo "INFO: manutencao automatica nao alterada. Revise crons antigos de limpeza."
    return
  fi
  cat > /usr/local/sbin/vpscloud-evolution-cleanup <<'CLEANUP'
#!/bin/sh
set -eu
printf '[%s] Evolution: verifique espaco e rotacao de logs.\n' "$(date -Iseconds)"
df -h /
CLEANUP
  chmod 700 /usr/local/sbin/vpscloud-evolution-cleanup
  printf '25 3 * * * root /usr/local/sbin/vpscloud-evolution-cleanup >> /var/log/vpscloud-evolution-cleanup.log 2>&1\n' > /etc/cron.d/vpscloud-evolution-cleanup
  chmod 644 /etc/cron.d/vpscloud-evolution-cleanup
}
install_log_rotation() {
  mkdir -p "$PROJECT_DIR/monitor"
  POLICY_TMP=$(mktemp "$PROJECT_DIR/monitor/.log-policy.XXXXXX")
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/a42b401e864f2837a582dba9ed5004c197c7823f/evolution-log-policy.sh" -o "$POLICY_TMP"
printf '%s  %s\n' 'e820658b3e9e46437fbbc2b1abd96c94a8efc6d8d88595208a9b51baee03c554' "$POLICY_TMP" | sha256sum -c - >/dev/null
  chmod 600 "$POLICY_TMP"
  mv -f "$POLICY_TMP" "$PROJECT_DIR/monitor/evolution-log-policy.sh"
  sh "$PROJECT_DIR/monitor/evolution-log-policy.sh"
}
install_mkauth_recibo_log_rotation() { :; } # Covered by the unified policy.
update_progress() { printf 'VPSCLOUD_PROGRESS:%s\n' "$1"; }
install_integrations() {
  if [ "${EVOLUTION_INSTALL_MONITOR:-1}" = 1 ]; then
    update_progress monitor
    /usr/local/sbin/evolution-install-monitor
  else
    /usr/local/sbin/evolution-install-monitor --key-only
  fi
  if [ -d /opt/mk-auth/admin ] && [ "${EVOLUTION_INSTALL_WEB_ADDON:-1}" = 1 ] && [ "${EVOLUTION_INSTALL_MONITOR:-1}" = 1 ]; then
    update_progress web
    /usr/local/sbin/evolution-install-web-addon
  fi
  if [ -d /opt/mk-auth/admin ] && [ "${EVOLUTION_INSTALL_RECIBO:-1}" = 1 ]; then
    update_progress receipts
    /usr/local/sbin/evolution-install-recibo
  fi
}
install_session_helpers() {
  HELPER_TMP=$(mktemp /usr/local/sbin/evolution-install-web-addon.tmp.XXXXXX)
  curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/a0c21c6a88d22c6b99d0a89549f239b0fa662a3b/evolution-install-web-addon.sh" -o "$HELPER_TMP"
  printf '%s  %s\n' 'd340b583643860fd48598cc9c5917f0a61a832a5e10f4fdde81e8c82fab48cc8' "$HELPER_TMP" | sha256sum -c - >/dev/null
  chmod 700 "$HELPER_TMP"
  mv -f "$HELPER_TMP" /usr/local/sbin/evolution-install-web-addon
  HELPER_TMP=$(mktemp /usr/local/sbin/evolution-install-recibo.tmp.XXXXXX)
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/4081747620ad4a6492a83448cab6f520d4497942/evolution-install-recibo.sh" -o "$HELPER_TMP"
printf '%s  %s\n' 'f833f8d3752694cc8cd5cef5b8971ef19b12fa0b18687f8662183a21450ef164' "$HELPER_TMP" | sha256sum -c - >/dev/null
  chmod 700 "$HELPER_TMP"
  mv -f "$HELPER_TMP" /usr/local/sbin/evolution-install-recibo

  HELPER_TMP=$(mktemp /usr/local/sbin/evolution-install-monitor.tmp.XXXXXX)
  if curl -fsSL "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/c5b1edf4079eb07cb7b9c309abb312d53b0b034b/evolution-install-monitor.sh" -o "$HELPER_TMP" &&
     printf '%s  %s\n' '306db340d46c7b3a932a346c6802dc16a14f5dfda22a5a31cd6fbe68ba29f804' "$HELPER_TMP" | sha256sum -c - >/dev/null 2>&1; then
    chmod 700 "$HELPER_TMP"
    mv -f "$HELPER_TMP" /usr/local/sbin/evolution-install-monitor
  else
    rm -f "$HELPER_TMP"
    echo "AVISO: auxiliar de monitoramento nao instalado; download ou hash invalido."
  fi
  HELPER_TMP=$(mktemp /usr/local/sbin/evolution-qr-terminal.tmp.XXXXXX)
  if curl -fsSL "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/e4095778b39b55d7224e38029d3dafddb6c044f3/evolution-qr-terminal.sh" -o "$HELPER_TMP" &&
     printf '%s  %s\n' '8ce1b975ea9765dd70cc92610e2c786cd6eb609bba34df264aa1206553502740' "$HELPER_TMP" | sha256sum -c - >/dev/null 2>&1; then
    chmod 700 "$HELPER_TMP"
    mv -f "$HELPER_TMP" /usr/local/sbin/evolution-qr-terminal
  else
    rm -f "$HELPER_TMP"
    echo "AVISO: auxiliar QR nao instalado; download ou hash invalido."
  fi
  HELPER_TMP=$(mktemp /usr/local/sbin/evolution-backup.tmp.XXXXXX)
  if curl -fsSL "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/e4095778b39b55d7224e38029d3dafddb6c044f3/evolution-backup.sh" -o "$HELPER_TMP" &&
     printf '%s  %s\n' 'faa0ee52499bd184f05ca2d1ed5548d9c8f1d633c4e3cbf44eb746ea8142b076' "$HELPER_TMP" | sha256sum -c - >/dev/null 2>&1; then
    chmod 700 "$HELPER_TMP"
    mv -f "$HELPER_TMP" /usr/local/sbin/evolution-backup
  else
    rm -f "$HELPER_TMP"
    echo "AVISO: auxiliar evolution-backup nao instalado; download ou hash invalido."
  fi
  HELPER_TMP=$(mktemp /usr/local/sbin/evolution-reconnect.tmp.XXXXXX)
  if curl -fsSL "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/e4095778b39b55d7224e38029d3dafddb6c044f3/evolution-reconnect.sh" -o "$HELPER_TMP" &&
     printf '%s  %s\n' '97f647f48daa4aabdd45f332c475df76d3cf888008c588131d4916022f9e9fae' "$HELPER_TMP" | sha256sum -c - >/dev/null 2>&1; then
    chmod 700 "$HELPER_TMP"
    mv -f "$HELPER_TMP" /usr/local/sbin/evolution-reconnect
  else
    rm -f "$HELPER_TMP"
    echo "AVISO: auxiliar evolution-reconnect nao instalado; download ou hash invalido."
  fi
}

# IMAGE-ARCHIVE-CLEANUP-BEGIN
cleanup_image_archives() {
  CLEANUP_STAGE=$(mktemp /usr/local/sbin/evolution-image-cleanup.tmp.XXXXXX)
  cat > "$CLEANUP_STAGE" <<'IMAGE_ARCHIVE_CLEANUP'
#!/usr/bin/env python3
import os,re,shutil,runpy,subprocess,urllib.request,urllib.error
from pathlib import Path
project=Path(os.environ.get('EVOLUTION_CLEANUP_PROJECT','/opt/vpscloud-evolution-v2'))
root=project/'backups'
lock=Path('/run/lock/vpscloud-evolution-session.lock')
if project.resolve()!=project or project.is_symlink() or root.is_symlink() or not root.is_dir():raise SystemExit(0)
helper=os.environ.get('EVOLUTION_SESSION_HELPER','/usr/local/sbin/evolution-reinstall.py')
guard=runpy.run_path(helper)['session_lock'](lock)
try:guard.__enter__()
except ValueError as error:
    print('INFO: limpeza de imagens adiada: '+str(error)+' Nova tentativa automatica em ate 5 minutos.')
    raise SystemExit(0)
try:
    if os.environ.get('EVOLUTION_CLEANUP_VERIFIED')!='1':
        try:
            state=subprocess.check_output(['docker','inspect','--format','{{.State.Running}}','evolution_v2_api','evolution_v2_postgres','evolution_v2_redis'],stderr=subprocess.DEVNULL,timeout=10).decode().split()
            if state!=['true','true','true']:raise ValueError('API ou dependencias paradas')
            # The container listens on 8080; the host publishes EVOLUTION_PORT (default 7070).
            import json
            info=json.loads(subprocess.check_output(['docker','inspect','evolution_v2_api'],stderr=subprocess.DEVNULL,timeout=10))[0]
            ports=info['NetworkSettings']['Ports']['8080/tcp'];port=int(ports[0]['HostPort'])
            if not 1<=port<=65535:raise ValueError('porta invalida')
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            for endpoint in ('/','/manager/'):
                with opener.open('http://127.0.0.1:'+str(port)+endpoint,timeout=5) as response:
                    if response.status!=200:raise ValueError('API/painel ainda indisponiveis')
        except Exception:
            print('INFO: limpeza de imagens aguardando API e painel saudaveis. Nova tentativa em ate 5 minutos.')
            raise SystemExit(0)
    removed=0
    for folder in root.iterdir():
        if folder.is_symlink() or not folder.is_dir() or not re.fullmatch(r'session-\d{8}-\d{6}-\d+',folder.name):continue
        image=folder/'api-image.tar'
        if image.is_symlink() or not image.is_file():continue
        manifest=folder/'SHA256SUMS'
        if manifest.is_symlink():continue
        if manifest.exists():
            original=folder/'SHA256SUMS.before-image-cleanup'
            if original.is_symlink():continue
            if not original.exists():shutil.copy2(str(manifest),str(original))
            text=manifest.read_text()
            lines=[line for line in text.splitlines(True) if not re.fullmatch(r'[0-9a-fA-F]{64} [ *]api-image\.tar\s*',line)]
            temp=folder/'SHA256SUMS.image-cleanup.tmp'
            if temp.exists() or temp.is_symlink():continue
            with temp.open('x') as stream:stream.write(''.join(lines))
            temp.chmod(manifest.stat().st_mode & 0o777)
            os.replace(str(temp),str(manifest))
        removed+=image.stat().st_size
        image.unlink()
    print('Imagens de backup removidas apos validacao: %.2f GiB. Backups dos dados preservados.'%(removed/1024**3))
finally:guard.__exit__(None,None,None)
IMAGE_ARCHIVE_CLEANUP
  chmod 700 "$CLEANUP_STAGE"
  mv -f "$CLEANUP_STAGE" /usr/local/sbin/evolution-image-cleanup.py
  cat > /etc/cron.d/vpscloud-evolution-image-cleanup <<'IMAGE_CLEANUP_CRON'
SHELL=/bin/sh
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
*/5 * * * * root /usr/bin/python3 /usr/local/sbin/evolution-image-cleanup.py >> /var/log/vpscloud-evolution-cleanup.log 2>&1
IMAGE_CLEANUP_CRON
  chmod 644 /etc/cron.d/vpscloud-evolution-image-cleanup
  EVOLUTION_CLEANUP_PROJECT="$PROJECT_DIR" EVOLUTION_CLEANUP_VERIFIED=1 python3 /usr/local/sbin/evolution-image-cleanup.py
}
# IMAGE-ARCHIVE-CLEANUP-END
record_installed_release() {
  [ "${EVOLUTION_MODE:-apply}" != web-addon ] || return 0
  if [ -f /usr/local/sbin/evolution-web-update.py ]; then python3 /usr/local/sbin/evolution-web-update.py --record-release; fi
}
choose_api_key() {
  CURRENT_API_KEY="${1:-}"
  API_KEY="${EVOLUTION_API_KEY:-}"
  if [ -z "$API_KEY" ] && [ -t 0 ]; then
    if [ -n "$CURRENT_API_KEY" ]; then
      printf 'API Key Global (texto visivel; Enter mantem a atual): '
    else
      printf 'Defina a API Key Global (texto visivel; Enter gera uma chave): '
    fi
    IFS= read -r API_KEY || { echo 'ERRO: leitura da chave cancelada.'; exit 1; }
  fi
  if [ -z "$API_KEY" ]; then API_KEY="$CURRENT_API_KEY"; fi
  if [ -z "$API_KEY" ]; then API_KEY="$(openssl rand -hex 32)"; fi
  case "$API_KEY" in *[!A-Za-z0-9._-]*) echo 'ERRO: use letras, numeros, ponto, hifen ou sublinhado na chave.'; exit 1 ;; esac
  [ "${#API_KEY}" -ge 6 ] && [ "${#API_KEY}" -le 128 ] || { echo 'ERRO: a chave precisa ter de 6 a 128 caracteres.'; exit 1; }
  export EVOLUTION_API_KEY="$API_KEY"
  if [ -t 0 ]; then printf 'API Key Global selecionada: %s\n' "$API_KEY"; fi
}
create_env() {
  if [ -s "$ENV_FILE" ]; then
    echo "Versao da API instalada: $API_VERSION_BEFORE"
  choose_api_key "$(env_value AUTHENTICATION_API_KEY)"
    sed "s/^AUTHENTICATION_API_KEY=.*/AUTHENTICATION_API_KEY=$API_KEY/" "$ENV_FILE" > "$ENV_FILE.tmp"
    grep -q '^AUTHENTICATION_API_KEY=' "$ENV_FILE.tmp" || printf 'AUTHENTICATION_API_KEY=%s\n' "$API_KEY" >> "$ENV_FILE.tmp"
    chmod 600 "$ENV_FILE.tmp"; mv -f "$ENV_FILE.tmp" "$ENV_FILE"
    return
  fi

  choose_api_key ""
  DB_PASSWORD="$(openssl rand -hex 24)"
  REDIS_PASSWORD="$(openssl rand -hex 24)"
  HOST_ADDRESS="$(
    hostname -I 2>/dev/null |
      awk '{print $1}'
  )"
  if [ -z "$HOST_ADDRESS" ]; then
    HOST_ADDRESS="127.0.0.1"
  fi
  SERVER_URL="${EVOLUTION_SERVER_URL:-http://${HOST_ADDRESS}:${API_PORT}}"

  cat > "$ENV_FILE" <<EOF
SERVER_NAME=EvolutionAPI
SERVER_TYPE=http
SERVER_PORT=8080
SERVER_URL=${SERVER_URL}
SERVER_DISABLE_DOCS=true
SERVER_DISABLE_MANAGER=false
LANGUAGE=pt-BR
CORS_ORIGIN=*
CORS_METHODS=POST,GET,PUT,DELETE,OPTIONS
CORS_CREDENTIALS=true
DATABASE_PROVIDER=postgresql
DATABASE_USER=evolution
DATABASE_PASSWORD=${DB_PASSWORD}
DATABASE_DB=evolution_api
DATABASE_CONNECTION_URI=postgresql://evolution:${DB_PASSWORD}@${PG_CONTAINER}:5432/evolution_api?schema=public
DATABASE_CONNECTION_CLIENT_NAME=mkauth_evolution_v2
DATABASE_SAVE_DATA_INSTANCE=true
DATABASE_SAVE_DATA_NEW_MESSAGE=true
DATABASE_SAVE_MESSAGE_UPDATE=false
DATABASE_SAVE_DATA_CONTACTS=true
DATABASE_SAVE_DATA_CHATS=true
DATABASE_SAVE_DATA_HISTORIC=true
DATABASE_SAVE_DATA_LABELS=true
DATABASE_SAVE_IS_ON_WHATSAPP=true
DATABASE_SAVE_IS_ON_WHATSAPP_DAYS=7
DATABASE_DELETE_MESSAGE=false
CACHE_REDIS_ENABLED=true
REDIS_PASSWORD=${REDIS_PASSWORD}
CACHE_REDIS_URI=redis://:${REDIS_PASSWORD}@${REDIS_CONTAINER}:6379/6
CACHE_REDIS_PREFIX_KEY=evolution-cache
CACHE_REDIS_TTL=604800
CACHE_REDIS_SAVE_INSTANCES=true
CACHE_LOCAL_ENABLED=true
CACHE_LOCAL_TTL=86400
AUTHENTICATION_API_KEY=${API_KEY}
AUTHENTICATION_EXPOSE_IN_FETCH_INSTANCES=false
LOG_LEVEL=ERROR,WARN,INFO,LOG
LOG_COLOR=true
LOG_BAILEYS=error
DEL_INSTANCE=false
DEL_TEMP_INSTANCES=true
WEBSOCKET_ENABLED=true
WEBSOCKET_GLOBAL_EVENTS=true
WEBSOCKET_ALLOWED_HOSTS=
QRCODE_LIMIT=30
QRCODE_COLOR=#198754
CONFIG_SESSION_PHONE_CLIENT=Evolution
CONFIG_SESSION_PHONE_NAME=Evolution
CHATWOOT_ENABLED=true
CHATWOOT_MESSAGE_DELETE=false
CHATWOOT_MESSAGE_READ=true
CHATWOOT_BOT_CONTACT=true
CHATWOOT_IMPORT_PLACEHOLDER_MEDIA_MESSAGE=false
TZ=America/Sao_Paulo
EOF
  chmod 600 "$ENV_FILE"
}

env_value() {
  sed -n "s/^$1=//p" "$ENV_FILE" |
    head -n 1
}

wait_postgres_redis() {
  i=0
  while [ "$i" -lt 60 ]; do
    if docker exec "$PG_CONTAINER" pg_isready -U evolution -d evolution_api >/dev/null 2>&1 &&
       docker exec -e REDISCLI_AUTH="$(env_value REDIS_PASSWORD)" "$REDIS_CONTAINER" redis-cli ping 2>/dev/null |
         grep -q PONG; then
      return
    fi
    i=$((i + 1))
    sleep 2
  done
  echo "ERRO: PostgreSQL ou Redis nao ficou pronto."
  exit 1
}

wait_api() {
  i=0
  CURL_STATUS=0
  echo 'Aguardando inicializacao da API...'
  while [ "$i" -lt 90 ]; do
    CURL_STATUS=0
    CODE=$(curl -sS --connect-timeout 2 --max-time 5 -o /dev/null -w '%{http_code}' \
      -H "apikey: $API_KEY" \
      "http://127.0.0.1:${API_PORT}/instance/fetchInstances" 2>/dev/null) || CURL_STATUS=$?
    if [ "$CODE" = "200" ] && [ "$CURL_STATUS" = 0 ]; then
      echo 'API pronta (HTTP 200).'
      return
    fi
    i=$((i + 1))
    if [ $((i % 15)) = 0 ]; then echo 'Aguardando inicializacao da API...'; fi
    sleep 2
  done
  echo "ERRO: Evolution API nao respondeu dentro do prazo (HTTP ${CODE:-000}; curl $CURL_STATUS). Consulte logs localmente, pois podem conter dados sensiveis."
  exit 1
}

upgrade_existing_api() {
  UPGRADE_HELPER=$(mktemp "$PROJECT_DIR/.upgrade-api.XXXXXX")
  curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/eb3acebc305241465d5b5595b6f50880cdae3aa8/evolution-upgrade-api.py" -o "$UPGRADE_HELPER"
  printf '%s  %s\n' 'f35887a20e3330976b7817028d2bbdd7b868eb3e78ebdd77deab1f2fcb31c727' "$UPGRADE_HELPER" | sha256sum -c - >/dev/null
  python3 "$UPGRADE_HELPER"
  rm -f "$UPGRADE_HELPER"
}
force_existing_pairing_reset() {
  RESET_HELPER=$(mktemp "$PROJECT_DIR/.reset-pairing.XXXXXX")
  curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/e4095778b39b55d7224e38029d3dafddb6c044f3/evolution-reset-pairing.py" -o "$RESET_HELPER"
  printf '%s  %s\n' 'a695f150bf055478fe2c2407222605e2dfc1bdb53de3678fa908cd7396ffb2b6' "$RESET_HELPER" | sha256sum -c - >/dev/null
  python3 "$RESET_HELPER"
  rm -f "$RESET_HELPER"
}
# PAIRING-POLICY-BEGIN
apply_existing_pairing_policy() {
  PAIRINGS_RESET=0
  case "$2" in 2.3.7|2.3.8) ;; *) echo 'ERRO: versao final nao validada; pareamentos preservados.'; return 1 ;; esac
  case "${EVOLUTION_FORCE_RECONNECT:-auto}" in
    0) echo 'Reconexao desativada explicitamente pelo operador.'; return 0 ;;
    1) ;;
    auto)
      echo 'API validada. Pareamentos WhatsApp preservados, inclusive na atualizacao de versao.'
      return 0
      ;;
    *) echo 'ERRO: EVOLUTION_FORCE_RECONNECT deve ser auto, 0 ou 1.'; return 1 ;;
  esac
  force_existing_pairing_reset
  PAIRINGS_RESET=1
}
# PAIRING-POLICY-END
patch_chat_button() {
  CHAT_BUNDLE="$1"
  # Execute only the patcher, never the API entrypoint. The bind mount is staging.
  docker run --rm -i --network none --entrypoint node \
    -v "$(dirname "$CHAT_BUNDLE"):/patch" "$API_IMAGE" - <<'MANAGER_PATCH'
const fs=require("fs");const dir="/patch";const files=fs.readdirSync(dir).filter(x=>/^index-.*\.js$/.test(x));
if(files.length!==1)throw Error("Manager bundle ambiguo");
const p=dir+"/"+files[0];let s=fs.readFileSync(p,"utf8");
const needle='className:"w-full justify-start gap-2 px-2 text-left",children:';
if(s.includes("VPSCLOUD_NEW_CHAT_V1"))process.exit(0);
const patch='className:"w-full justify-start gap-2 px-2 text-left",onClick:()=>{const x=window.prompt("Numero do destinatario com DDI e DDD");if(x===null)return;let y=x.replace(/[^0-9]/g,"");if(y.length===10||y.length===11)y="55"+y;if(y.length<12||y.length>15){window.alert("Informe um numero com DDI e DDD");return}m(y+"@s.whatsapp.net")},children:';
if(s.includes(patch))process.exit(0);
if(s.split(needle).length!==2)throw Error("Manager desconhecido: botao Chat");
// Resolve the existing navigation callback in this exact Chat component.
const at=s.indexOf(needle);const prefix=s.slice(Math.max(0,at-2000),at);
const nav=prefix.match(/const ([A-Za-z_$][\w$]*)=([A-Za-z_$][\w$]*)=>\{[A-Za-z_$][\w$]*\(`\/manager\/instance\/\$\{[A-Za-z_$][\w$]*\}\/chat\/\$\{\2\}`\)\};return/);
if(!nav)throw Error("Componente Chat nao reconhecido");
s=s.replace(needle,patch.replace("m(y+",nav[1]+"(y+"))+"\n/* VPSCLOUD_NEW_CHAT_V1 */\n";
require("child_process").execFileSync(process.execPath,["--input-type=module","--check"],{input:s,stdio:["pipe","ignore","pipe"]});
fs.writeFileSync(p+".tmp",s);fs.renameSync(p+".tmp",p);
MANAGER_PATCH
}
recover_active_rollback() {
  python3 - <<'RECOVER_ACTIVE_ROLLBACK'
import json, os, subprocess, sys, time
from pathlib import Path
API='evolution_v2_api'
PROJECT=Path('/opt/vpscloud-evolution-v2')
def run(*args):
    return subprocess.check_output(list(args),stderr=subprocess.DEVNULL,universal_newlines=True).strip()
def inspect(name):
    return json.loads(run('docker','inspect',name))[0]
def main():
    os.umask(0o077)
    stopped=inspect(API)
    if stopped['State']['Running']: return
    candidates=[n for n in run('docker','ps','--format','{{.Names}}').splitlines() if n.startswith(API+'_rollback_')]
    if not candidates: return
    if len(candidates)!=1: raise ValueError('Multiplos rollbacks ativos; recuperacao automatica bloqueada.')
    old=candidates[0]; active=inspect(old)
    if not active['State']['Running']: raise ValueError('Rollback nao esta ativo; recuperacao abortada.')
    for item in [stopped,active]:
        conf=item['Config']; host=item['HostConfig']
        if host.get('NetworkMode')!='evolution_v2_net' or not conf.get('Image','').startswith(('evoapicloud/evolution-api:','evoapicloud/evolution-api@sha256:')):
            raise ValueError('Imagem ou rede nao reconhecida; recuperacao bloqueada.')
    ports=active['HostConfig'].get('PortBindings') or {}
    if ports != stopped['HostConfig'].get('PortBindings') or not any(p.get('HostPort')=='7070' for p in ports.get('8080/tcp',[]) or []):
        raise ValueError('Portas divergentes; recuperacao automatica bloqueada.')
    def env(item): return dict(x.split('=',1) for x in item['Config'].get('Env',[]) if '=' in x)
    a,b=env(active),env(stopped)
    for field in ['DATABASE_CONNECTION_URI','CACHE_REDIS_URI']:
        if not a.get(field) or a[field]!=b.get(field): raise ValueError('Bancos divergentes; recuperacao automatica bloqueada.')
    def mounts(item):
        return sorted((x['Type'],x.get('Name') or x.get('Source'),x['Destination'],x.get('RW')) for x in item.get('Mounts',[]) if x['Destination']!='/evolution/ops-monitor')
    if mounts(active)!=mounts(stopped): raise ValueError('Volumes divergentes; recuperacao automatica bloqueada.')
    stamp=time.strftime('%Y%m%d-%H%M%S')+'-'+str(os.getpid())
    folder=PROJECT/'backups'/('recover-active-rollback-'+stamp)
    folder.mkdir(parents=True,mode=0o700)
    (folder/'containers.json').write_text(json.dumps([stopped,active]))
    saved=API+'_stopped_'+stamp
    # Never start the failed API or restart the live rollback.
    run('docker','update','--restart=no',API)
    run('docker','rename',API,saved)
    try: run('docker','rename',old,API)
    except Exception:
        run('docker','rename',saved,API)
        raise
    print('Rollback ativo recuperado como evolution_v2_api, sem reiniciar. Backup: '+str(folder))
if __name__=='__main__':
    try: main()
    except Exception as error:
        print(str(error) if isinstance(error,ValueError) else 'Falha ao recuperar nomes; confira os containers e o backup privado.',file=sys.stderr)
        sys.exit(1)
RECOVER_ACTIVE_ROLLBACK
}
patch_existing_v2() {
  echo "Evolution V2 existente detectada. Verificando versao; pareamentos serao preservados se a API ja estiver atualizada."
  [ -s "$ENV_FILE" ] || { echo "ERRO: ENV ausente; nenhuma alteracao aplicada."; exit 1; }
  if [ "$(docker inspect --format '{{.State.Running}}' "$API_CONTAINER")" != true ] && docker ps --format '{{.Names}}' | grep -q '^evolution_v2_api_rollback_'; then
    recover_active_rollback
  fi
  [ "$(docker inspect --format '{{.State.Running}}' "$API_CONTAINER")" = true ] || { echo "ERRO: API parada; recuperacao manual necessaria."; exit 1; }
  [ "$(docker inspect --format '{{.HostConfig.NetworkMode}}' "$API_CONTAINER")" = "$NETWORK" ] || { echo "ERRO: topologia nao padrao; PATCH abortado."; exit 1; }
  for dependency in "$PG_CONTAINER" "$REDIS_CONTAINER"; do
    [ "$(docker inspect --format '{{.State.Running}}' "$dependency")" = true ] || { echo "ERRO: dependencia parada ou ausente."; exit 1; }
  done
  ensure_reinstall_helper
  API_VERSION_BEFORE="$(docker exec "$API_CONTAINER" node -p "String(require('/evolution/package.json').version).replace(/^v/,'')")"
  choose_api_key "$(env_value AUTHENTICATION_API_KEY)"
  docker update --restart=always "$API_CONTAINER" "$PG_CONTAINER" "$REDIS_CONTAINER" >/dev/null
  [ -d "$MANAGER_DIR" ] || { echo "ERRO: Manager nao encontrado em $MANAGER_DIR."; exit 1; }
  JS="$(find "$MANAGER_DIR/assets" -maxdepth 1 -type f -name 'index-*.js' | head -n 1)"
  [ -n "$JS" ] && [ -f "$JS" ] || { echo "ERRO: bundle JS do Manager nao encontrado."; exit 1; }
  STAMP="$(date +%Y%m%d-%H%M%S)"
  PATCH_BACKUP="$PROJECT_DIR/backups/manager-before-patch-$STAMP"
  mkdir -p "$PROJECT_DIR/backups"; cp -a "$MANAGER_DIR" "$PATCH_BACKUP"
  echo "Backup do Manager: $PATCH_BACKUP"
  CHANGED=0
  if grep -q 'placeholder:"16999998888"' "$JS"; then
    echo "OK: placeholder sem DDI ja aplicado."
  elif grep -q 'placeholder:"5511999999999"' "$JS"; then
    sed -i 's/placeholder:"5511999999999"/placeholder:"16999998888"/g' "$JS"; CHANGED=1
    echo "PATCH: placeholder sem DDI aplicado."
  else
    echo "INFO: Manager sem placeholder no campo de numero; nenhuma alteracao necessaria."
  fi
  if ! grep -qF '.length===10' "$JS" || ! grep -qF '.length===11' "$JS" || { ! grep -qF '"55"+h.number.replace' "$JS" && ! grep -qF '"55"+d.number.replace' "$JS"; }; then
    if grep -qF 'number:h.number===""?null:h.number' "$JS"; then
      sed -i 's@number:h\.number===""?null:h\.number@...(h.number==null||h.number===""?{}:{number:h.number.replace(/[^0-9]/g,"").length===10||h.number.replace(/[^0-9]/g,"").length===11?"55"+h.number.replace(/[^0-9]/g,""):h.number.replace(/[^0-9]/g,"")})@g' "$JS"
      CHANGED=1; echo "PATCH: normalizacao 10/11 digitos + DDI 55 aplicada."
    elif grep -qF 'number:d.number===""?null:d.number' "$JS"; then
      sed -i 's@number:d\.number===""?null:d\.number@...(d.number==null||d.number===""?{}:{number:d.number.replace(/[^0-9]/g,"").length===10||d.number.replace(/[^0-9]/g,"").length===11?"55"+d.number.replace(/[^0-9]/g,""):d.number.replace(/[^0-9]/g,"")})@g' "$JS"
      CHANGED=1; echo "PATCH: normalizacao 10/11 digitos + DDI 55 aplicada (d.number)."
    else echo "ERRO: rotina de numero nao reconhecida."; rm -rf "$MANAGER_DIR"; cp -a "$PATCH_BACKUP" "$MANAGER_DIR"; exit 1; fi
  else echo "OK: normalizacao 10/11 digitos + DDI 55 ja aplicada."; fi
  if ! grep -q 'document.execCommand("copy")' "$JS"; then
    if grep -qF 'const U5=e=>{navigator.clipboard.writeText(e),me.success("Copiado para a área de transferência")};' "$JS"; then
      sed -i 's@const U5=e=>{navigator.clipboard.writeText(e),me.success("Copiado para a área de transferência")};@const U5=e=>{const t=()=>{const n=document.createElement("textarea");n.value=e,n.style.position="fixed",n.style.opacity="0",document.body.appendChild(n),n.focus(),n.select();const r=document.execCommand("copy");n.remove(),r?me.success("Copiado para a área de transferência"):me.error("Não foi possível copiar")};navigator.clipboard\&\&window.isSecureContext?navigator.clipboard.writeText(e).then(()=>me.success("Copiado para a área de transferência")).catch(t):t()};@g' "$JS"
      CHANGED=1; echo "PATCH: clipboard seguro aplicado."
    else echo "ERRO: rotina de clipboard nao reconhecida."; rm -rf "$MANAGER_DIR"; cp -a "$PATCH_BACKUP" "$MANAGER_DIR"; exit 1; fi
  else echo "OK: clipboard seguro ja aplicado."; fi
  if [ ! -s "$MANAGER_DIR/logo-header.jpg" ]; then curl -fsSL "$LOGO_URL" -o "$MANAGER_DIR/logo-header.jpg"; CHANGED=1; echo "PATCH: logo personalizada instalada."; fi
  LOGO_FILES="$(grep -RIlE 'https://evolution-api\.com/files/evo/evolution-logo(-white)?\\.svg' "$MANAGER_DIR" 2>/dev/null || true)"
  if [ -n "$LOGO_FILES" ]; then
    for FILE in $LOGO_FILES; do sed -i -e "s#${OLD_LOGO_URL}#/manager/logo-header.jpg#g" -e "s#${OLD_LOGO_URL_ALT}#/manager/logo-header.jpg#g" "$FILE"; done
    CHANGED=1; echo "PATCH: referencias da logo personalizadas."
  else echo "OK: referencias antigas da logo nao encontradas."; fi
  if ! patch_chat_button "$JS"; then
    cp -a "$PATCH_BACKUP/." "$MANAGER_DIR/"
    echo "ERRO: patch de conversa abortado; Manager restaurado."; exit 1
  fi
  chmod -R a+rX "$MANAGER_DIR"
  if ! grep -qF '.length===10' "$JS" || ! grep -qF '.length===11' "$JS" || { ! grep -qF '"55"+h.number.replace' "$JS" && ! grep -qF '"55"+d.number.replace' "$JS"; } || ! grep -q 'navigator.clipboard' "$JS" || ! grep -q 'document.execCommand("copy")' "$JS" || ! grep -q '/manager/logo-header.jpg' "$JS"; then
    echo "ERRO: validacao final falhou. Restaurando backup."; rm -rf "$MANAGER_DIR"; cp -a "$PATCH_BACKUP" "$MANAGER_DIR"; exit 1
  fi
  CODE="$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:${API_PORT}/" || true)"
  [ "$CODE" = "200" ] || { echo "ERRO: API existente nao respondeu HTTP 200 (retorno: $CODE)."; exit 1; }
  if [ "$CHANGED" -eq 0 ]; then echo "Manager ja estava corrigido. Verificando API e atualizando componentes."; else echo "PATCH concluido e validado com sucesso."; fi
  install_log_rotation
  install_mkauth_recibo_log_rotation
  ensure_reinstall_helper
  install_session_helpers
  /usr/local/sbin/evolution-install-monitor --prepare-only
  upgrade_existing_api
  install_integrations
  update_progress finish
  API_VERSION_AFTER="$(docker exec "$API_CONTAINER" node -e "(async()=>{const v=String(require('/evolution/package.json').version).replace(/^v/,'');if(!['2.3.7','2.3.8'].includes(v))process.exit(1);const r=await fetch('http://127.0.0.1:8080/instance/fetchInstances',{headers:{apikey:process.env.AUTHENTICATION_API_KEY},signal:AbortSignal.timeout(5000)});if(!r.ok||!Array.isArray(await r.json()))process.exit(1);console.log(v)})().catch(()=>process.exit(1))")"
  apply_existing_pairing_policy "$API_VERSION_BEFORE" "$API_VERSION_AFTER"
  retire_legacy_v1
  echo "API: HTTP $CODE"
  install_daily_cleanup
  cleanup_image_archives
  if [ "$PAIRINGS_RESET" = 1 ]; then
    echo 'V2 atualizada e pareamentos encerrados. Conecte novamente pelo QR Code.'
  else
    echo 'V2 verificada e componentes atualizados. Pareamentos WhatsApp preservados; nenhum novo QR solicitado.'
  fi
  python3 "$REINSTALL_HELPER" --record-identity
  record_installed_release
  exit 0
}
# WEB-ADDON-MODE-BEGIN
if [ "${EVOLUTION_MODE:-apply}" = web-addon ]; then
  [ -d /opt/mk-auth/admin ] || { echo 'ERRO: MK-AUTH nao encontrado.'; exit 1; }
  [ "$(docker inspect --format '{{.State.Running}}' "$API_CONTAINER")" = true ] || { echo 'ERRO: API precisa estar ativa para instalar o addon.'; exit 1; }
  case "$(docker exec "$API_CONTAINER" node -p "require('/evolution/package.json').version")" in 2.3.7|2.3.8) ;; *) echo 'ERRO: API compativel 2.3.7 ou 2.3.8 necessaria; use o modo normal.'; exit 1 ;; esac
  ensure_reinstall_helper
  install_session_helpers
  /usr/local/sbin/evolution-install-monitor
  /usr/local/sbin/evolution-install-web-addon
  cleanup_image_archives
  python3 "$REINSTALL_HELPER" --record-identity
  echo 'Addon web instalado. Pareamentos preservados; nenhum logout solicitado.'
  exit 0
fi
# WEB-ADDON-MODE-END
# Instalacao nova/migracao V1; se V2 ja existir, aplica somente patches seguros.
if docker container inspect "$API_CONTAINER" >/dev/null 2>&1; then patch_existing_v2; fi
for existing in "$PG_CONTAINER" "$REDIS_CONTAINER"; do
  if docker container inspect "$existing" >/dev/null 2>&1; then
    echo "ERRO: encontrado $existing sem o container $API_CONTAINER."
    echo "Estado parcial detectado; instalacao automatica abortada para proteger os dados."
    exit 1
  fi
done

ensure_reinstall_helper
create_env
API_KEY="$(env_value AUTHENTICATION_API_KEY)"
if [ -z "$API_KEY" ]; then
  echo "ERRO: AUTHENTICATION_API_KEY ausente no arquivo de configuracao."
  exit 1
fi

echo "Baixando imagens..."
docker pull "$PG_IMAGE"
docker pull "$REDIS_IMAGE"
docker pull "$API_IMAGE"

retire_legacy_v1

docker network inspect "$NETWORK" >/dev/null 2>&1 ||
  docker network create "$NETWORK" >/dev/null
docker volume inspect "$PG_VOLUME" >/dev/null 2>&1 ||
  docker volume create "$PG_VOLUME" >/dev/null
docker volume inspect "$REDIS_VOLUME" >/dev/null 2>&1 ||
  docker volume create "$REDIS_VOLUME" >/dev/null



docker run -d \
  --log-driver json-file \
  --log-opt max-size=10m \
  --log-opt max-file=3 \
  --name "$PG_CONTAINER" \
  --restart always \
  --network "$NETWORK" \
  -e POSTGRES_USER=evolution \
  -e POSTGRES_PASSWORD="$(env_value DATABASE_PASSWORD)" \
  -e POSTGRES_DB=evolution_api \
  -v "$PG_VOLUME:/var/lib/postgresql/data" \
  "$PG_IMAGE" >/dev/null

docker run -d \
  --log-driver json-file \
  --log-opt max-size=10m \
  --log-opt max-file=3 \
  --name "$REDIS_CONTAINER" \
  --restart always \
  --network "$NETWORK" \
  -v "$REDIS_VOLUME:/data" \
  "$REDIS_IMAGE" \
  redis-server --appendonly yes --requirepass "$(env_value REDIS_PASSWORD)" >/dev/null

wait_postgres_redis

# Extract files from a stopped container; no WhatsApp socket is started here.
EXTRACT_CONTAINER="evolution_v2_manager_extract_$$"
docker create --name "$EXTRACT_CONTAINER" "$API_IMAGE" >/dev/null
if [ -e "$MANAGER_DIR.new" ]; then
  echo "ERRO: staging anterior encontrado; preserve e revise $MANAGER_DIR.new"
  docker rm "$EXTRACT_CONTAINER" >/dev/null
  exit 1
fi
mkdir -p "$MANAGER_DIR.new"
if ! docker cp "$EXTRACT_CONTAINER:/evolution/manager/dist/." "$MANAGER_DIR.new/"; then
  docker rm "$EXTRACT_CONTAINER" >/dev/null
  exit 1
fi
docker rm "$EXTRACT_CONTAINER" >/dev/null
curl -fsSL "$LOGO_URL" -o "$MANAGER_DIR.new/logo-header.jpg"

MAGIC="$(od -An -tx1 -N3 "$MANAGER_DIR.new/logo-header.jpg" | tr -d ' \n')"
if [ "$MAGIC" != "ffd8ff" ]; then
  echo "ERRO: logo baixado do GitHub nao e JPEG valido."
  exit 1
fi

MATCHES="$(
  grep -RIlE 'https://evolution-api\.com/files/evo/evolution-logo(-white)?\.svg' "$MANAGER_DIR.new" 2>/dev/null || true
)"
if [ -z "$MATCHES" ]; then
  echo "ERRO: URL original do logo nao encontrada no Manager."
  exit 1
fi
for FILE in $MATCHES; do
  sed -i -e "s#${OLD_LOGO_URL}#/manager/logo-header.jpg#g" -e "s#${OLD_LOGO_URL_ALT}#/manager/logo-header.jpg#g" "$FILE"
done

NUMBER_MATCHES="$(
  grep -RIlF 'number:h.number===""?null:h.number' "$MANAGER_DIR.new" 2>/dev/null || true
)"
if [ -z "$NUMBER_MATCHES" ]; then
  echo "ERRO: rotina original do campo de numero nao encontrada no Manager."
  exit 1
fi
for FILE in $NUMBER_MATCHES; do
  sed -i \
    's@number:h\.number===""?null:h\.number@...(h.number==null||h.number===""?{}:{number:h.number.replace(/[^0-9]/g,"").length===10||h.number.replace(/[^0-9]/g,"").length===11?"55"+h.number.replace(/[^0-9]/g,""):h.number.replace(/[^0-9]/g,"")})@g' \
    "$FILE"
done

PLACEHOLDER_MATCHES="$(
  grep -RIlF 'placeholder:"5511999999999"' "$MANAGER_DIR.new" 2>/dev/null || true
)"
if [ -n "$PLACEHOLDER_MATCHES" ]; then
  for FILE in $PLACEHOLDER_MATCHES; do
    sed -i 's/placeholder:"5511999999999"/placeholder:"16999998888"/g' "$FILE"
  done
  echo "PATCH: placeholder do numero atualizado."
else
  echo "INFO: esta versao do Manager nao possui placeholder no campo de numero; seguindo sem altera-lo."
fi

COPY_MATCHES="$(
  grep -RIlF 'const U5=e=>{navigator.clipboard.writeText(e),me.success("Copiado para a área de transferência")};' "$MANAGER_DIR.new" 2>/dev/null || true
)"
if [ -z "$COPY_MATCHES" ]; then
  echo "ERRO: rotina original do botao copiar nao encontrada no Manager."
  exit 1
fi
for FILE in $COPY_MATCHES; do
  sed -i \
    's@const U5=e=>{navigator.clipboard.writeText(e),me.success("Copiado para a área de transferência")};@const U5=e=>{const t=()=>{const n=document.createElement("textarea");n.value=e,n.style.position="fixed",n.style.opacity="0",document.body.appendChild(n),n.focus(),n.select();const r=document.execCommand("copy");n.remove(),r?me.success("Copiado para a área de transferência"):me.error("Não foi possível copiar")};navigator.clipboard\&\&window.isSecureContext?navigator.clipboard.writeText(e).then(()=>me.success("Copiado para a área de transferência")).catch(t):t()};@g' \
    "$FILE"
done
patch_chat_button "$(find "$MANAGER_DIR.new/assets" -maxdepth 1 -name 'index-*.js' | head -1)"
if [ -d "$MANAGER_DIR" ]; then
  mv "$MANAGER_DIR" "$MANAGER_DIR.previous.$(date +%Y%m%d-%H%M%S)"
fi
mv "$MANAGER_DIR.new" "$MANAGER_DIR"
chmod -R a+rX "$MANAGER_DIR"

docker run -d \
  --log-driver json-file \
  --log-opt max-size=10m \
  --log-opt max-file=3 \
  --name "$API_CONTAINER" \
  --restart always \
  --network "$NETWORK" \
  --env-file "$ENV_FILE" \
  -p "${API_PORT}:8080" \
  -v "$MANAGER_DIR:/evolution/manager/dist:ro" \
  "$API_IMAGE" >/dev/null

wait_api

# No legacy deployment is retired automatically.
echo "INFO: limpeza da V1 identificada concluida antes da criacao da V2."

install_daily_cleanup
install_log_rotation
install_mkauth_recibo_log_rotation
install_session_helpers
install_integrations

cleanup_image_archives
echo
python3 "$REINSTALL_HELPER" --record-identity
record_installed_release
echo "Evolution API v2 instalada com sucesso."
echo "Porta: $API_PORT"
echo "Manager: $(env_value SERVER_URL)/manager"
echo "Global API Key: consulte AUTHENTICATION_API_KEY em $ENV_FILE (arquivo protegido)"
echo "Evolution v1: removida quando identificada; backup privado preservado. Conecte o WhatsApp por novo QR."
docker ps -a --filter name=evolution_v2_ \
  --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'

