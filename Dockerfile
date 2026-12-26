# changedetection.io from its own image, pinned to a release. The wrapper sets the password
# before the port opens, checks the variables and the volume, runs the app without root, and
# shows a page that says what to fix instead of restarting in a loop.
FROM dgtlmoon/changedetection.io:0.71.5

COPY railway/ /usr/local/share/railway/
COPY railway/railway_run.py /app/railway_run.py

# With the password in SALTED_PASS, the page templates still ask only the settings file whether
# there is one, so the sign-in page shows strangers the version and the menu. And a check gives
# up after 60 seconds in the queue for Chrome, which is short when Chrome takes one page at a
# time. The greps stop the build when a new version changes those lines: check then whether the
# changes are still needed.
RUN set -eu; \
    f=/app/changedetectionio/__init__.py; \
    old="has_password = datastore.data\['settings'\]\['application'\]\['password'\] != False$"; \
    [ "$(grep -c "$old" "$f")" = 1 ]; \
    sed -i "s/$old/has_password = bool(datastore.data['settings']['application']['password'] or os.getenv('SALTED_PASS'))/" "$f"; \
    f=/app/changedetectionio/content_fetchers/playwright.py; \
    [ "$(grep -c "connect_over_cdp(self.browser_connection_url, timeout=60000)" "$f")" = 1 ]; \
    sed -i "s/connect_over_cdp(self.browser_connection_url, timeout=60000)/connect_over_cdp(self.browser_connection_url, timeout=170000)/" "$f"; \
    python3 -m compileall -q /app; \
    [ "$(sha256sum /docker-entrypoint.sh | cut -c1-16)" = "$(cat /usr/local/share/railway/upstream-entrypoint.sha)" ]; \
    chmod 0755 /usr/local/share/railway/entrypoint.sh; chmod 0644 /app/railway_run.py; \
    bash -n /usr/local/share/railway/entrypoint.sh; \
    for p in /usr/local/share/railway/*.py; do python3 -c "import ast,sys; ast.parse(open(sys.argv[1]).read())" "$p"; done; \
    useradd --uid 1000 --home-dir /tmp --no-create-home --shell /usr/sbin/nologin app

# X-Forwarded-* counts only when it comes from Railway's proxy (100.64.0.0/10), which writes two
# addresses: the visitor's, then its own edge's. The wait after wrong passwords goes by the first.
# Screenshots of long pages are taken in pieces of 3000 pixels instead of 10000: one large piece
# alone could use up a small Chrome service's memory.
# Files are flushed to the volume at once, so a hard stop can't leave an empty one.
ENV PORT=5000 LOGGER_LEVEL=INFO SCREENSHOT_CHUNK_HEIGHT=3000 FORCE_FSYNC_DATA_IS_CRITICAL=true USE_X_SETTINGS=1 USE_X_SETTINGS_PROXY_COUNT=2 \
    USE_X_SETTINGS_TRUSTED_PROXIES=100.64.0.0/10
EXPOSE 5000
ENTRYPOINT ["/usr/local/share/railway/entrypoint.sh"]
CMD []
