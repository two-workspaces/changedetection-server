#!/bin/bash
# Runs changedetection.io on Railway: checks, the password, then the app. Starts as root only to
# prepare the volume; the app runs as user 1000. A problem that needs a fix shows a page on $PORT.
set -uo pipefail
umask 022
cd /app || exit 1

R=/usr/local/share/railway
export PORT="${PORT:-5000}" HOME=/tmp
APP_PID=''

log() { echo "railway: $*"; }
as_app() { setpriv --reuid=1000 --regid=1000 --clear-groups "$@"; }

# notice "TITLE<newline>BODY": stay on the page until a variable changes and redeploys
notice() {
  log "stopped: $1"
  exec setpriv --reuid=1000 --regid=1000 --clear-groups \
    python3 "$R/notice.py" "$PORT" "$(head -n 1 <<<"$1")" "$(tail -n +2 <<<"$1")"
}

on_term() {
  trap '' TERM INT
  log 'stopping'
  [ -n "$APP_PID" ] && kill -TERM "$APP_PID" 2>/dev/null && wait "$APP_PID"
  exit 0
}
trap on_term TERM INT

# --- memory. Some Railway machines have no memory.max and start with about half their limit
# visible as MemTotal, so without the file only a rough guess is possible.
limit=$(cat /sys/fs/cgroup/memory.max 2>/dev/null || echo max)
if [[ "$limit" =~ ^[0-9]+$ ]]; then
  mem_mb=$((limit / 1048576)); seen="limit ${mem_mb} MB"
  if [ "$mem_mb" -lt "${MIN_MEMORY_MB:-400}" ]; then
    notice "not enough memory
This service has ${mem_mb} MB of memory and changedetection.io needs at least 400 MB.
Raise the limit in the service's settings, then redeploy."
  fi
else
  mem_mb=$(($(awk '/^MemTotal/ {print $2}' /proc/meminfo) / 1024)); seen="no limit file, ${mem_mb} MB visible"
fi

out=$(python3 "$R/check.py" vars 2>&1) || notice "$out"

# --- volume
if ! grep -q ' /datastore ' /proc/mounts; then
  notice "no volume is attached
changedetection.io keeps your watches and their history in /datastore. Without a volume there, the next deploy would delete them.
Attach a volume to this service with the mount path /datastore, then redeploy."
fi
[ "$(stat -c %u /datastore)" = 1000 ] || log 'giving the volume to the user the app runs as'
find /datastore ! -uid 1000 -exec chown -h 1000:1000 {} + 2>/dev/null
if ! as_app touch /datastore/.write-test 2>/dev/null; then
  notice "the volume is not writable
changedetection.io could not write to /datastore. The volume may be full: make it larger in its settings, then redeploy."
fi
rm -f /datastore/.write-test

# --- the password. SALTED_PASS is upstream's own setting for it: the app is closed from the
# first request, and the password can't be removed on the settings page.
SALTED_PASS=$(as_app python3 "$R/check.py" password) && [ -n "$SALTED_PASS" ] || notice "the password could not be stored
changedetection.io could not write its password to the volume. The volume may be full: make it larger in its settings, then redeploy."
export SALTED_PASS
unset PASSWORD

[ "${BASE_URL:-}" = 'https://' ] && unset BASE_URL
export BASE_URL="${BASE_URL:-${RAILWAY_PUBLIC_DOMAIN:+https://$RAILWAY_PUBLIC_DOMAIN}}"
[ -n "$BASE_URL" ] || unset BASE_URL
[ -n "${PLAYWRIGHT_DRIVER_URL:-}" ] || unset PLAYWRIGHT_DRIVER_URL

# A check in Chrome starts a helper process of about 60 MB here, so the number of checks at
# once follows the memory.
if [ -z "${FETCH_WORKERS:-}" ]; then
  if [ "$mem_mb" -lt 900 ]; then FETCH_WORKERS=3; elif [ "$mem_mb" -lt 1900 ]; then FETCH_WORKERS=5; else FETCH_WORKERS=10; fi
fi
export FETCH_WORKERS

if [ -n "${EXTRA_PACKAGES:-}" ]; then
  log "installing EXTRA_PACKAGES: $EXTRA_PACKAGES"
  # shellcheck disable=SC2086
  pip3 install --no-cache-dir --root-user-action=ignore $EXTRA_PACKAGES || notice "EXTRA_PACKAGES could not be installed
pip could not install: $EXTRA_PACKAGES
The deploy log says why. Correct the names or delete the variable, then redeploy."
fi

# Says in the log whether Chrome is there. The app works without it.
if [ -n "${PLAYWRIGHT_DRIVER_URL:-}" ]; then
  as_app python3 "$R/browser_check.py" &
else
  log 'PLAYWRIGHT_DRIVER_URL is not set: pages are fetched with plain HTTP only'
fi

log "starting changedetection.io on port $PORT with $FETCH_WORKERS checks at once; memory: $seen"
# The app comes back by itself when it is killed (out of memory). When it can't even start, the
# page says so instead of restarting for ever.
quick=0
while :; do
  began=$SECONDS
  # not as_app: a function in the background is a subshell, and signals would stop only that
  setpriv --reuid=1000 --regid=1000 --clear-groups python3 /app/railway_run.py -d /datastore &
  APP_PID=$!
  wait "$APP_PID"; rc=$?
  log "changedetection.io stopped with code $rc"
  if [ $((SECONDS - began)) -lt 60 ]; then quick=$((quick + 1)); else quick=0; fi
  [ $quick -ge 3 ] && notice "it stops right after starting
changedetection.io stopped three times in a row within a minute, last with code $rc. The deploy log has its own message.
Code 137 means it ran out of memory. Your watches are still on the volume. A redeploy tries again."
  sleep 3 &
  wait $!
done
