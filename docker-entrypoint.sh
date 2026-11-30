#!/bin/sh
# Démarre FricheScore sans privilèges administrateur : le volume /data (y compris une base créée par une
# version précédente lancée en root) est confié à l'utilisateur « frichescore », puis le processus change d'identité.
set -e
if [ "$(id -u)" = "0" ]; then
  mkdir -p /data
  chown -R frichescore:frichescore /data
  exec setpriv --reuid=frichescore --regid=frichescore --init-groups "$@"
fi
exec "$@"
