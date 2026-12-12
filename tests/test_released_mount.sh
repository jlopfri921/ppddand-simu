#!/bin/sh
set -eu
# Only synthetic data in the disposable CI deployment.
export RELEASED_HOST_DIRECTORY="$(mktemp -d)"
trap 'rm -rf "$RELEASED_HOST_DIRECTORY"' EXIT
mkdir "$RELEASED_HOST_DIRECTORY/1"
printf '%s' 'synthetic private resource' > "$RELEASED_HOST_DIRECTORY/1/fixture"
chmod 755 "$RELEASED_HOST_DIRECTORY" "$RELEASED_HOST_DIRECTORY/1"
chmod 644 "$RELEASED_HOST_DIRECTORY/1/fixture"
compose() {
  docker compose -f compose.yml -f compose.https.yml -f compose.released.yml "$@"
}
check() {
  compose exec -T backend python -c 'import os; from pathlib import Path; p=Path(os.environ["RELEASED_PRIVATE_ROOT"])/"1"/"fixture"; assert p.read_text()=="synthetic private resource"; assert p.is_file()'
  compose exec -T backend python -c 'import errno,os; from pathlib import Path; p=Path(os.environ["RELEASED_PRIVATE_ROOT"])/"write-test"; 
try: p.write_text("must not write")
except OSError as e: assert e.errno==errno.EROFS,e
else: raise AssertionError("Private mount writable")'
}
compose up -d --no-deps --force-recreate backend
check
compose up -d --no-deps --force-recreate backend
check
test "$(cat "$RELEASED_HOST_DIRECTORY/1/fixture")" = 'synthetic private resource'
# Restore default deployment before subsequent tests.
docker compose -f compose.yml -f compose.https.yml up -d --no-deps --force-recreate backend
echo "Private bind mount persistence and read-only checks passed"
