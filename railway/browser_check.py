"""Logs once whether the Chrome service answers. Pages set to plain fetching don't need it."""
import os
import socket
import time
from urllib.parse import urlsplit

url = urlsplit(os.environ['PLAYWRIGHT_DRIVER_URL'].strip('"'))
host, port = url.hostname, url.port or (443 if url.scheme == 'wss' else 80)
error = ''
for _ in range(24):
    try:
        socket.create_connection((host, port), timeout=5).close()
        print(f'railway: Chrome answers at {host}:{port}', flush=True)
        break
    except OSError as e:
        error = e
        time.sleep(5)
else:
    print(f'railway: Chrome does not answer at {host}:{port} ({error}). Watches that use Chrome will show an error '
          'until it does; watches with plain fetching work without it.', flush=True)
