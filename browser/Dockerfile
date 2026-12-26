# Chrome for pages that need JavaScript: upstream's sockpuppetbrowser with the smaller
# chrome-headless-shell, pinned by digest because that tag moves. The wrapper listens on IPv4 and
# IPv6, limits the number of browsers to what the memory allows, and keeps pages away from
# private addresses.
FROM dgtlmoon/sockpuppetbrowser:chrome-headless-shell@sha256:f8df745f75f8ee3622f141658a10559b1b2ecdbbd8540d759800cf4c25490081

USER root
COPY entrypoint.sh chrome guard.py /usr/local/share/railway/
RUN set -eu; \
    chmod 0755 /usr/local/share/railway/entrypoint.sh /usr/local/share/railway/chrome; \
    sh -n /usr/local/share/railway/entrypoint.sh; \
    sh -n /usr/local/share/railway/chrome; \
    python3 -c "import ast; ast.parse(open('/usr/local/share/railway/guard.py').read())"; \
    test -x /usr/bin/chrome-headless-shell
USER chrome

ENV CHROME_BIN=/usr/local/share/railway/chrome IGNORE_USER_DATA_DIR=true \
    SCREEN_WIDTH=1280 SCREEN_HEIGHT=1024 LOG_LEVEL=SUCCESS STATS_REFRESH_SECONDS=60
EXPOSE 3000
ENTRYPOINT []
CMD ["/usr/local/share/railway/entrypoint.sh"]
