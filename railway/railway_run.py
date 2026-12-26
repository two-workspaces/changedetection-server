"""Starts changedetection.io with one change: when a check in Chrome fails because the Chrome
service is down or out of memory, the watch says that in plain words. Upstream shows Playwright's
own message, like "Page.evaluate: Target crashed"."""
import changedetectionio

PLAIN = 'or set this watch to the plain HTTP client under Edit, Request'
CRASHED = ('Page crashed', 'Target crashed', 'Unable to capture screenshot', 'browser has been closed')


def explain_browser_errors():
    from changedetectionio.content_fetchers import playwright
    from changedetectionio.content_fetchers.exceptions import BrowserConnectError
    upstream_run = playwright.fetcher.run

    async def run(self, *args, **kwargs):
        try:
            return await upstream_run(self, *args, **kwargs)
        except Exception as e:
            text = str(e)
            if 'connect_over_cdp' in text:
                raise BrowserConnectError(
                    msg='Chrome is not available: the Chrome service did not answer in time. Check in Railway that it is '
                        f'running, {PLAIN}. ({text.splitlines()[0][:200]})') from e
            if any(t in text for t in CRASHED):
                raise BrowserConnectError(
                    msg='Chrome stopped while it was loading this page, most likely because the Chrome service ran out of '
                        f'memory. Large pages need 1 GB: raise the limit of the Chrome service in Railway, {PLAIN}. '
                        f'({text.splitlines()[0][:200]})') from e
            raise

    playwright.fetcher.run = run


if __name__ == '__main__':
    explain_browser_errors()
    changedetectionio.main()
