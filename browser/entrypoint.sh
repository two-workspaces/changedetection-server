#!/bin/sh
# Limits the number of browsers at once to what the memory allows, then runs upstream's server.
# Some Railway machines have no memory.max and start with about half their limit visible.
limit=$(cat /sys/fs/cgroup/memory.max 2>/dev/null || echo max)
case "$limit" in
  '' | *[!0-9]*) mem=$(($(awk '/^MemTotal/ {print $2}' /proc/meminfo) / 1024)); seen="no limit file, ${mem} MB visible" ;;
  *) mem=$((limit / 1048576)); seen="limit ${mem} MB" ;;
esac

case "${MAX_CONCURRENT_CHROME_PROCESSES:-}" in
  '' | *[!0-9]* | 0)
    n=$((mem / 900)); [ $n -lt 1 ] && n=1; [ $n -gt 4 ] && n=4
    MAX_CONCURRENT_CHROME_PROCESSES=$n ;;
esac
export MAX_CONCURRENT_CHROME_PROCESSES
echo "railway: up to $MAX_CONCURRENT_CHROME_PROCESSES browser(s) at once; memory: $seen"
[ "$mem" -ge 900 ] || echo 'railway: with less than 1 GB, small and medium pages work but large ones can run out of memory'
python3 /usr/local/share/railway/guard.py &
# An empty host listens on IPv4 and IPv6; "::" would be IPv6 only.
exec /usr/local/bin/entrypoint.sh --host ''
