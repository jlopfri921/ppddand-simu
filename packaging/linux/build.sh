#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
commit=$(git rev-parse HEAD)
export SOURCE_DATE_EPOCH=$(git log -1 --format=%ct)
export TZ=UTC
out=$(realpath -m "${1:-out-linux}")
mkdir "$out"
umask 022
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
python3 tools/build_source_package.py --commit "$commit" --output "$stage/source"
mkdir "$stage/kit"
unzip -q "$stage/source/"'*.zip' -d "$stage/kit"
cd "$stage"
materials=kit/ppddand-simu/packaging/linux
install -m 755 "$materials/menu" "$materials/ppddand" kit/
sed "s/@COMMIT@/$commit/g" "$materials/LEEME-Linux.txt" > kit/LEEME-Linux.txt
cp "$materials/header" header
base=$stage/pkg/usr/lib/ppddand-simu
mkdir -p "$stage/pkg"/{DEBIAN,usr/bin,usr/lib,usr/share/applications,usr/share/doc/ppddand-simu}
cp -a kit "$base"
ln -s ../lib/ppddand-simu/ppddand "$stage/pkg/usr/bin/ppddand"
cp kit/ppddand-simu/LICENSE "$stage/pkg/usr/share/doc/ppddand-simu/copyright"
cp kit/LEEME-Linux.txt "$stage/pkg/usr/share/doc/ppddand-simu/"
cat >"$stage/pkg/DEBIAN/control" <<'EOF'
Package: ppddand-simu
Version: 1.0.0-10
Architecture: all
Section: education
Priority: optional
Maintainer: PPDDAND-SIMU <jlopfri921@users.noreply.github.com>
Depends: python3 (>= 3.9), bash
Suggests: iproute2, docker-ce | docker.io, docker-compose-plugin | docker-compose-v2
Homepage: https://github.com/jlopfri921/ppddand-simu
Description: Simulador educativo de pruebas de diagnostico
 Aplicacion local con entornos de prueba y administracion separados.
 Requiere un motor Docker con Compose 2.24.4 o posterior para arrancar.
EOF
for mode in probar detener;do
 label='PPDDAND-SIMU · Probar'
 if [ "$mode" = detener ];then label='PPDDAND-SIMU · Detener prueba';fi
 cat >"$stage/pkg/usr/share/applications/ppddand-simu-$mode.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=$label
Exec=/usr/lib/ppddand-simu/menu $mode
Terminal=true
Icon=applications-education
Categories=Education;
EOF
done
find "$stage/pkg" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group -Zxz -z6 --build "$stage/pkg" "$out/ppddand-simu_1.0.0-10_all.deb"
payload=$stage/kit.tar.gz
tar --sort=name --mtime=@$SOURCE_DATE_EPOCH --owner=0 --group=0 --numeric-owner -czf "$payload" -C kit .
run=$out/ppddand-simu-1.0.0-linux.run
sed "s/@HASH@/$(sha256sum "$payload"|cut -d' ' -f1)/" header > "$run"
cat "$payload" >> "$run"
chmod +x "$run"
cp kit/LEEME-Linux.txt "$out/"
(cd "$out";sha256sum *.deb *.run LEEME-Linux.txt > SHA256SUMS-Linux.txt)
