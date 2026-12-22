#!/bin/sh
set -eu
umask 077
[ "$(id -u)" = 0 ] || exit 1
PROJECT=/opt/vpscloud-evolution-v2
STAGE=$(mktemp -d "$PROJECT/.web-addon.XXXXXX")
mkdir -p "$STAGE/addon/evolution"
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/e43b142ec810119a915873eb61011101fce4480e/evolution-install-web-addon.py" -o "$STAGE/evolution-install-web-addon.py"
printf '%s  %s\n' '9745aef8b9ebbdfff24d16050b52a1a54dcbb71bed4b152b57db6772466c114e' "$STAGE/evolution-install-web-addon.py" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/eb3acebc305241465d5b5595b6f50880cdae3aa8/addon/evolution/index.php" -o "$STAGE/addon/evolution/index.php"
printf '%s  %s\n' '25d091734ce20dd6d26123bc045e79174e8cc43a3b13d034c1352e56ea342cf0' "$STAGE/addon/evolution/index.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/e43b142ec810119a915873eb61011101fce4480e/addon/evolution/native-menu.js" -o "$STAGE/addon/evolution/native-menu.js"
printf '%s  %s\n' '8a6a9906991b174974449a0af11e10b18c33039789568de92e5ad31c30eee8e7' "$STAGE/addon/evolution/native-menu.js" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/evolution/reauth.php" -o "$STAGE/addon/evolution/reauth.php"
printf '%s  %s\n' '4396c3899330032c25c47baef19b81ac231b68658df1b7829450ab04de070a16' "$STAGE/addon/evolution/reauth.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/e43b142ec810119a915873eb61011101fce4480e/addon/evolution/title-photo.php" -o "$STAGE/addon/evolution/title-photo.php"
printf '%s  %s\n' '4f96921c92d73ddb7b1c67e91b344ba1d289c77e797c2014df3e18c7ee34a06c' "$STAGE/addon/evolution/title-photo.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/evolution/title-photo.js" -o "$STAGE/addon/evolution/title-photo.js"
printf '%s  %s\n' '5082075764404ccc1bb504f8592b6531f1e1ee4b2835973120d7e0a9f5b300df' "$STAGE/addon/evolution/title-photo.js" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/evolution/menu-recovery.js" -o "$STAGE/addon/evolution/menu-recovery.js"
printf '%s  %s\n' 'a586934639a9e9ea3eb72429006dd227b11c0a27ce630f12042fb1a8e867898a' "$STAGE/addon/evolution/menu-recovery.js" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/e43b142ec810119a915873eb61011101fce4480e/addon/evolution/server-test.php" -o "$STAGE/addon/evolution/server-test.php"
printf '%s  %s\n' '9f63ec841ec80179514f5ac1f5b2d7cd38cbc8be48ed35146dbb401332921738' "$STAGE/addon/evolution/server-test.php" | sha256sum -c - >/dev/null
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
