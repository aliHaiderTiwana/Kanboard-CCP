#!/bin/sh
set -eu
# No host database or host network. Keep the scratch copy between controlled restarts.
mkdir -p /tmp/kb
cd /tmp/kb
if [ ! -e /tmp/ready ]; then
  for x in app assets libs vendor tests index.php jsonrpc.php config.default.php cli favicon.ico healthcheck.php composer.json composer.lock robots.txt; do
    if [ -e "/src/$x" ]; then cp -R "/src/$x" ./; fi
  done
  chmod -R u+rwX .
  mkdir -p data plugins
  cat >config.php <<'PHP'
<?php
define('DB_DRIVER','sqlite');
define('API_AUTHENTICATION_TOKEN','test');
PHP
  sed 's#http://127.0.0.1/#http://127.0.0.1:8088/#g' tests/integration.sqlite.xml > tests/ccp-integration.xml
  touch /tmp/ready
fi
exec php -d display_errors=0 -d log_errors=1 -S 127.0.0.1:8088 -t /tmp/kb
