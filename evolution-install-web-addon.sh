#!/bin/sh
set -eu
umask 077
[ "$(id -u)" = 0 ] || exit 1
PROJECT=/opt/vpscloud-evolution-v2
STAGE=$(mktemp -d "$PROJECT/.web-addon.XXXXXX")
mkdir -p "$STAGE/addon/evolution"
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/b077e7613a81d907ea8e4b29ad1af4158bbb642d/evolution-install-web-addon.py" -o "$STAGE/evolution-install-web-addon.py"
printf '%s  %s\n' '0f917d18906f34c1c65fb7701b4ae2d966dc6f1226050a4ff9cdba8f52e9b838' "$STAGE/evolution-install-web-addon.py" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/674177fc0395db66952f9b387d07a084760aa67e/addon/evolution/index.php" -o "$STAGE/addon/evolution/index.php"
printf '%s  %s\n' '63e1516633ee1bac48465398c1bc2bfb4b0ddb6c83932183b2fadc432c46dce8' "$STAGE/addon/evolution/index.php" | sha256sum -c - >/dev/null
curl -fsSL --retry 3 "https://raw.githubusercontent.com/brsxdlols/VPSCLOUD-EVOLUTIONV2/2b4c22b3638086e059cac0de26141eb7248b72e5/addon/evolution/native-menu.js" -o "$STAGE/addon/evolution/native-menu.js"
printf '%s  %s\n' 'a31ce6da519f5567b3b57221672841b7cc595136b6e1ec349acd846ea4510484' "$STAGE/addon/evolution/native-menu.js" | sha256sum -c - >/dev/null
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
python3 "$STAGE/evolution-install-web-addon.py"
rm -f "$STAGE/evolution-install-web-addon.py" "$STAGE/addon/evolution/index.php" "$STAGE/addon/evolution/native-menu.js" "$STAGE/addon/evolution/reauth.php"
rm -f "$STAGE/addon/evolution/title-photo.php" "$STAGE/addon/evolution/title-photo.js"
rm -f "$STAGE/addon/evolution/menu-recovery.js"
rm -f "$STAGE/addon/evolution/server-test.php"
rmdir "$STAGE/addon/evolution" "$STAGE/addon" "$STAGE"
