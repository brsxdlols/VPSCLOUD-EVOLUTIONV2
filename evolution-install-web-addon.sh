#!/bin/sh
set -eu
umask 077
[ "$(id -u)" = 0 ] || exit 1
PROJECT=/opt/vpscloud-evolution-v2
STAGE=$(mktemp -d "$PROJECT/.web-addon.XXXXXX")
mkdir -p "$STAGE/addon/evolution"
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/56a80e3e2a0dd7b668b33bbc1bc5907c56281c62/evolution-install-web-addon.py" -o "$STAGE/evolution-install-web-addon.py"
printf '%s  %s\n' 'd1e690f47ac313ae2f32fcb39711c9d7e747407d47c59029f4ec9af9eaa5deff' "$STAGE/evolution-install-web-addon.py" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/eb3acebc305241465d5b5595b6f50880cdae3aa8/addon/evolution/index.php" -o "$STAGE/addon/evolution/index.php"
printf '%s  %s\n' '25d091734ce20dd6d26123bc045e79174e8cc43a3b13d034c1352e56ea342cf0' "$STAGE/addon/evolution/index.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b10d5e60f296cfefd4904b0c0d6c5d075821fdbc/addon/evolution/native-menu.js" -o "$STAGE/addon/evolution/native-menu.js"
printf '%s  %s\n' '78ca358c3591ca2886d678c1f91671375d4591607a8cff7c4084ccf63e0c180c' "$STAGE/addon/evolution/native-menu.js" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/evolution/reauth.php" -o "$STAGE/addon/evolution/reauth.php"
printf '%s  %s\n' '4396c3899330032c25c47baef19b81ac231b68658df1b7829450ab04de070a16' "$STAGE/addon/evolution/reauth.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/674177fc0395db66952f9b387d07a084760aa67e/addon/evolution/title-photo.php" -o "$STAGE/addon/evolution/title-photo.php"
printf '%s  %s\n' '1c7d78903f30a042e2e7decf5956bf16112f4ce615ae4e7eaf4968bc73368d90' "$STAGE/addon/evolution/title-photo.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/evolution/title-photo.js" -o "$STAGE/addon/evolution/title-photo.js"
printf '%s  %s\n' '5082075764404ccc1bb504f8592b6531f1e1ee4b2835973120d7e0a9f5b300df' "$STAGE/addon/evolution/title-photo.js" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/evolution/menu-recovery.js" -o "$STAGE/addon/evolution/menu-recovery.js"
printf '%s  %s\n' 'a586934639a9e9ea3eb72429006dd227b11c0a27ce630f12042fb1a8e867898a' "$STAGE/addon/evolution/menu-recovery.js" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/674177fc0395db66952f9b387d07a084760aa67e/addon/evolution/server-test.php" -o "$STAGE/addon/evolution/server-test.php"
printf '%s  %s\n' '53eee5abaec157d795c9e2ac1302108bf178ad42a0c4c5897d5755640a461622' "$STAGE/addon/evolution/server-test.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/eb3acebc305241465d5b5595b6f50880cdae3aa8/evolution-web-update.py" -o "$STAGE/evolution-web-update.py"
printf '%s  %s\n' 'd2af5f906db68688c60517444783015e62aaef771549271d2e37f1d27682763d' "$STAGE/evolution-web-update.py" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/eb3acebc305241465d5b5595b6f50880cdae3aa8/addon/evolution/update.php" -o "$STAGE/addon/evolution/update.php"
printf '%s  %s\n' 'ed201c4e7d8097ac876f96cf6ad3dca1e013dd1f99b23dffd3fddb54ab73072e' "$STAGE/addon/evolution/update.php" | sha256sum -c - >/dev/null
python3 "$STAGE/evolution-install-web-addon.py"
rm -f "$STAGE/evolution-install-web-addon.py" "$STAGE/addon/evolution/index.php" "$STAGE/addon/evolution/native-menu.js" "$STAGE/addon/evolution/reauth.php"
rm -f "$STAGE/addon/evolution/title-photo.php" "$STAGE/addon/evolution/title-photo.js"
rm -f "$STAGE/addon/evolution/menu-recovery.js"
rm -f "$STAGE/addon/evolution/server-test.php" "$STAGE/addon/evolution/update.php" "$STAGE/evolution-web-update.py"
rmdir "$STAGE/addon/evolution" "$STAGE/addon" "$STAGE"
