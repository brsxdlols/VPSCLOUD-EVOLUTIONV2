#!/bin/sh
set -eu
umask 077
[ "$(id -u)" = 0 ] || exit 1
PROJECT=/opt/vpscloud-evolution-v2
STAGE=$(mktemp -d "$PROJECT/.web-addon.XXXXXX")
mkdir -p "$STAGE/addon/evolution"
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/41d1ade5c2149d3c51124d6ef90ce0e1599f42ab/evolution-install-web-addon.py" -o "$STAGE/evolution-install-web-addon.py"
printf '%s  %s\n' '0f917d18906f34c1c65fb7701b4ae2d966dc6f1226050a4ff9cdba8f52e9b838' "$STAGE/evolution-install-web-addon.py" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/41d1ade5c2149d3c51124d6ef90ce0e1599f42ab/addon/evolution/index.php" -o "$STAGE/addon/evolution/index.php"
printf '%s  %s\n' '0d907559634de657172649b0316580a24cfa87e3c8e647092af9095f39b9b8ec' "$STAGE/addon/evolution/index.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/41d1ade5c2149d3c51124d6ef90ce0e1599f42ab/addon/evolution/native-menu.js" -o "$STAGE/addon/evolution/native-menu.js"
printf '%s  %s\n' '4e608964039853e84ffe725c3a22130fccf322e1e04463c154bfd0b80d879e0c' "$STAGE/addon/evolution/native-menu.js" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/41d1ade5c2149d3c51124d6ef90ce0e1599f42ab/addon/evolution/reauth.php" -o "$STAGE/addon/evolution/reauth.php"
printf '%s  %s\n' '4396c3899330032c25c47baef19b81ac231b68658df1b7829450ab04de070a16' "$STAGE/addon/evolution/reauth.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/41d1ade5c2149d3c51124d6ef90ce0e1599f42ab/addon/evolution/title-photo.php" -o "$STAGE/addon/evolution/title-photo.php"
printf '%s  %s\n' '4598d431fb916341477664d2d4d7d24e5d108bc1de1c89b9c2b16331fab67366' "$STAGE/addon/evolution/title-photo.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/41d1ade5c2149d3c51124d6ef90ce0e1599f42ab/addon/evolution/title-photo.js" -o "$STAGE/addon/evolution/title-photo.js"
printf '%s  %s\n' '5082075764404ccc1bb504f8592b6531f1e1ee4b2835973120d7e0a9f5b300df' "$STAGE/addon/evolution/title-photo.js" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/41d1ade5c2149d3c51124d6ef90ce0e1599f42ab/addon/evolution/menu-recovery.js" -o "$STAGE/addon/evolution/menu-recovery.js"
printf '%s  %s\n' 'a586934639a9e9ea3eb72429006dd227b11c0a27ce630f12042fb1a8e867898a' "$STAGE/addon/evolution/menu-recovery.js" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/41d1ade5c2149d3c51124d6ef90ce0e1599f42ab/addon/evolution/server-test.php" -o "$STAGE/addon/evolution/server-test.php"
printf '%s  %s\n' '40ac1ac89fb33ff40f13c37cfd097e3fc85d79f85fa66e3d05b2a5937da53131' "$STAGE/addon/evolution/server-test.php" | sha256sum -c - >/dev/null
python3 "$STAGE/evolution-install-web-addon.py"
rm -f "$STAGE/evolution-install-web-addon.py" "$STAGE/addon/evolution/index.php" "$STAGE/addon/evolution/native-menu.js" "$STAGE/addon/evolution/reauth.php"
rm -f "$STAGE/addon/evolution/title-photo.php" "$STAGE/addon/evolution/title-photo.js"
rm -f "$STAGE/addon/evolution/menu-recovery.js"
rm -f "$STAGE/addon/evolution/server-test.php"
rmdir "$STAGE/addon/evolution" "$STAGE/addon" "$STAGE"
