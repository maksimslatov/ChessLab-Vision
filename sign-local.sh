#!/bin/bash
# Sign only the local panel. No system trust changes, no login-keychain imports.
set -euo pipefail
umask 077
app=$1
id=io.github.maksimslatov.ChessLabVision
[[ "$(plutil -extract CFBundleIdentifier raw "$app/Contents/Info.plist")" = "$id" ]]
home="$HOME/Library/Application Support/ChessLabVision/Signing"
mkdir -p "$home"
chmod 700 "$home"
work=$(mktemp -d)
kc="$work/build.keychain-db"
cleanup(){
    if [ -f "$kc" ]; then security delete-keychain "$kc" >/dev/null; fi
    rm -rf -- "$work"
}
trap cleanup EXIT
if [ ! -s "$home/panel.p12" ]; then
    # An app-specific non-CA signing identity. Never regenerate it on updates.
    if [ -e "$home/panel.crt" ]; then echo "Yerel imza eksik." >&2; exit 1; fi
    openssl req -x509 -newkey rsa:3072 -noenc -days 3650 -sha256 \
        -keyout "$work/key.pem" -out "$work/cert.pem" -subj '/CN=ChessLab Vision Local Code Signing/' \
        -addext 'basicConstraints=critical,CA:FALSE' -addext 'keyUsage=critical,digitalSignature' \
        -addext 'extendedKeyUsage=critical,codeSigning' 2>"$work/req.log" || { tail -2 "$work/req.log"; exit 1; }
    openssl pkcs12 -export -inkey "$work/key.pem" -in "$work/cert.pem" -out "$work/panel.p12" \
       -keypbe PBE-SHA1-3DES -certpbe PBE-SHA1-3DES -macalg sha1 -passout pass:
    mv "$work/panel.p12" "$home/panel.p12"
    mv "$work/cert.pem" "$home/panel.crt"
fi
fp=$(openssl x509 -in "$home/panel.crt" -noout -fingerprint -sha1 | cut -d= -f2 | tr -d ':')
secret=$(openssl rand -hex 32)
security create-keychain -p "$secret" "$kc"
security unlock-keychain -p "$secret" "$kc"
openssl pkcs12 -in "$home/panel.p12" -nocerts -noenc -passin pass: -out "$work/sign.pem"
openssl pkcs12 -export -inkey "$work/sign.pem" -in "$home/panel.crt" -out "$work/import.p12" \
    -keypbe PBE-SHA1-3DES -certpbe PBE-SHA1-3DES -macalg sha1 -passout "pass:$secret"
security import "$work/import.p12" -P "$secret" -k "$kc" -T /usr/bin/codesign >/dev/null
security set-key-partition-list -S apple-tool:,apple: -s -k "$secret" "$kc" >/dev/null
req="identifier \"$id\" and certificate leaf = H\"$fp\""
codesign --force --timestamp=none --keychain "$kc" --sign "$fp" -r="designated => $req" "$app"
codesign --verify --strict -R="$req" "$app"
