#!/bin/sh
set -eu
umask 077
[ "$(id -u)" = 0 ] || exit 1
PROJECT=/opt/vpscloud-evolution-v2
STAGE=$(mktemp -d "$PROJECT/.web-addon.XXXXXX")
mkdir -p "$STAGE/addon/evolution"
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/fa0d0468730ca2e6bddd33787bcf99e7fd5d69f4/evolution-install-web-addon.py" -o "$STAGE/evolution-install-web-addon.py"
printf '%s  %s\n' '053a351709b23befd7c7471d35d54d3294e145de21d46de779a0fc7991d05f36' "$STAGE/evolution-install-web-addon.py" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/eb3acebc305241465d5b5595b6f50880cdae3aa8/addon/evolution/index.php" -o "$STAGE/addon/evolution/index.php"
printf '%s  %s\n' '25d091734ce20dd6d26123bc045e79174e8cc43a3b13d034c1352e56ea342cf0' "$STAGE/addon/evolution/index.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/61dd90440060d4732675205e14bc4336e72a1671/addon/evolution/native-menu.js" -o "$STAGE/addon/evolution/native-menu.js"
printf '%s  %s\n' '343689c4a6408f49fff8e8c372cb70b548a0828c56533e66b91696ed5f18d18c' "$STAGE/addon/evolution/native-menu.js" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/evolution/reauth.php" -o "$STAGE/addon/evolution/reauth.php"
printf '%s  %s\n' '4396c3899330032c25c47baef19b81ac231b68658df1b7829450ab04de070a16' "$STAGE/addon/evolution/reauth.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/e43b142ec810119a915873eb61011101fce4480e/addon/evolution/title-photo.php" -o "$STAGE/addon/evolution/title-photo.php"
printf '%s  %s\n' '4f96921c92d73ddb7b1c67e91b344ba1d289c77e797c2014df3e18c7ee34a06c' "$STAGE/addon/evolution/title-photo.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/evolution/title-photo.js" -o "$STAGE/addon/evolution/title-photo.js"
printf '%s  %s\n' '5082075764404ccc1bb504f8592b6531f1e1ee4b2835973120d7e0a9f5b300df' "$STAGE/addon/evolution/title-photo.js" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/addon/evolution/menu-recovery.js" -o "$STAGE/addon/evolution/menu-recovery.js"
printf '%s  %s\n' 'a586934639a9e9ea3eb72429006dd227b11c0a27ce630f12042fb1a8e867898a' "$STAGE/addon/evolution/menu-recovery.js" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/61dd90440060d4732675205e14bc4336e72a1671/addon/evolution/server-test.php" -o "$STAGE/addon/evolution/server-test.php"
printf '%s  %s\n' '10f72f0563213a759ef5f37e2917953fa1eb376b51dbb1250d73ba1f76c4a2ac' "$STAGE/addon/evolution/server-test.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/eb3acebc305241465d5b5595b6f50880cdae3aa8/evolution-web-update.py" -o "$STAGE/evolution-web-update.py"
printf '%s  %s\n' 'd2af5f906db68688c60517444783015e62aaef771549271d2e37f1d27682763d' "$STAGE/evolution-web-update.py" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/eb3acebc305241465d5b5595b6f50880cdae3aa8/addon/evolution/update.php" -o "$STAGE/addon/evolution/update.php"
printf '%s  %s\n' 'ed201c4e7d8097ac876f96cf6ad3dca1e013dd1f99b23dffd3fddb54ab73072e' "$STAGE/addon/evolution/update.php" | sha256sum -c - >/dev/null
mkdir -p "$STAGE/addon/evolution/vendor/fpdf/font"
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/61dd90440060d4732675205e14bc4336e72a1671/addon/evolution/test-media.php" -o "$STAGE/addon/evolution/test-media.php"
printf '%s  %s\n' '54811cd960b37ff99a151a5fb36c3473ea6fbc2b4448a77ffb04f84592798ca6' "$STAGE/addon/evolution/test-media.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/fa0d0468730ca2e6bddd33787bcf99e7fd5d69f4/addon/evolution/vendor/fpdf/fpdf.php" -o "$STAGE/addon/evolution/vendor/fpdf/fpdf.php"
printf '%s  %s\n' 'bd846c18901b7a715d6b8e3db0337b49c6fe7d5e2ca34465965922fc154d74e8' "$STAGE/addon/evolution/vendor/fpdf/fpdf.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/fa0d0468730ca2e6bddd33787bcf99e7fd5d69f4/addon/evolution/vendor/fpdf/font/helvetica.php" -o "$STAGE/addon/evolution/vendor/fpdf/font/helvetica.php"
printf '%s  %s\n' 'ba1eecab9f0f40048ec2cc501b1fcf1ab94f8390d0f1792ddea1e792266ea04e' "$STAGE/addon/evolution/vendor/fpdf/font/helvetica.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/fa0d0468730ca2e6bddd33787bcf99e7fd5d69f4/addon/evolution/vendor/fpdf/font/helveticab.php" -o "$STAGE/addon/evolution/vendor/fpdf/font/helveticab.php"
printf '%s  %s\n' '964c3be41689d32a2242aae7af9608c2dad0e73765cbdc45d3ce79af15d9af90' "$STAGE/addon/evolution/vendor/fpdf/font/helveticab.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/fa0d0468730ca2e6bddd33787bcf99e7fd5d69f4/addon/evolution/vendor/fpdf/license.txt" -o "$STAGE/addon/evolution/vendor/fpdf/license.txt"
printf '%s  %s\n' '331e28eae58bd7da633eac4bf251d4747c7db95a3bd092a6ef2625ea8d892cbe' "$STAGE/addon/evolution/vendor/fpdf/license.txt" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/fa0d0468730ca2e6bddd33787bcf99e7fd5d69f4/addon/evolution/vendor/fpdf/README.md" -o "$STAGE/addon/evolution/vendor/fpdf/README.md"
printf '%s  %s\n' 'fb3ae27d494e5c625723d65fa7695358c89240f0d178c02d8070dc24a2269361' "$STAGE/addon/evolution/vendor/fpdf/README.md" | sha256sum -c - >/dev/null
python3 "$STAGE/evolution-install-web-addon.py"
rm -f "$STAGE/evolution-install-web-addon.py" "$STAGE/addon/evolution/index.php" "$STAGE/addon/evolution/native-menu.js" "$STAGE/addon/evolution/reauth.php"
rm -f "$STAGE/addon/evolution/title-photo.php" "$STAGE/addon/evolution/title-photo.js"
rm -f "$STAGE/addon/evolution/menu-recovery.js"
rm -f "$STAGE/addon/evolution/server-test.php" "$STAGE/addon/evolution/update.php" "$STAGE/evolution-web-update.py"
rm -f "$STAGE/addon/evolution/test-media.php"
rm -f "$STAGE/addon/evolution/vendor/fpdf/fpdf.php"
rm -f "$STAGE/addon/evolution/vendor/fpdf/font/helvetica.php"
rm -f "$STAGE/addon/evolution/vendor/fpdf/font/helveticab.php"
rm -f "$STAGE/addon/evolution/vendor/fpdf/license.txt"
rm -f "$STAGE/addon/evolution/vendor/fpdf/README.md"
rmdir "$STAGE/addon/evolution/vendor/fpdf/font" "$STAGE/addon/evolution/vendor/fpdf" "$STAGE/addon/evolution/vendor"
rmdir "$STAGE/addon/evolution" "$STAGE/addon" "$STAGE"
