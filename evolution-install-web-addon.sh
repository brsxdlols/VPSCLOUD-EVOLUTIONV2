#!/bin/sh
set -eu
umask 077
[ "$(id -u)" = 0 ] || exit 1
PROJECT=/opt/vpscloud-evolution-v2
STAGE=$(mktemp -d "$PROJECT/.web-addon.XXXXXX")
mkdir -p "$STAGE/addon/evolution"
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b10d5e60f296cfefd4904b0c0d6c5d075821fdbc/evolution-install-web-addon.py" -o "$STAGE/evolution-install-web-addon.py"
printf '%s  %s\n' 'b22af83a43b85ae946083f7068a7792e0cf937b7b3c8a645f87e0d0f5bd13429' "$STAGE/evolution-install-web-addon.py" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/fa50a39c7246fa383aa96f501894e37dc66a62dd/addon/evolution/index.php" -o "$STAGE/addon/evolution/index.php"
printf '%s  %s\n' '35d2c2611b4ddd872ecf00f65ed90de3cc5302a9cd112cabcdf7a71ee3db55c3' "$STAGE/addon/evolution/index.php" | sha256sum -c - >/dev/null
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
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/61ded783341b5db26f96d311ffc2c3fa40d2980e/evolution-web-update.py" -o "$STAGE/evolution-web-update.py"
printf '%s  %s\n' '7c5339a47a5f66a3a60c8eb64620afc5c09559e55132929c2da2226d9769db66' "$STAGE/evolution-web-update.py" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/0191e70d854d89f441d7e676218615c2876a80bb/addon/evolution/update.php" -o "$STAGE/addon/evolution/update.php"
printf '%s  %s\n' '067c024ed5845d20fd11b92c19bf5b3a40e4baa00eb923f74625b783e2cf1711' "$STAGE/addon/evolution/update.php" | sha256sum -c - >/dev/null
python3 "$STAGE/evolution-install-web-addon.py"
rm -f "$STAGE/evolution-install-web-addon.py" "$STAGE/addon/evolution/index.php" "$STAGE/addon/evolution/native-menu.js" "$STAGE/addon/evolution/reauth.php"
rm -f "$STAGE/addon/evolution/title-photo.php" "$STAGE/addon/evolution/title-photo.js"
rm -f "$STAGE/addon/evolution/menu-recovery.js"
rm -f "$STAGE/addon/evolution/server-test.php" "$STAGE/addon/evolution/update.php" "$STAGE/evolution-web-update.py"
rmdir "$STAGE/addon/evolution" "$STAGE/addon" "$STAGE"
