"""Starts changedetection.io with one change: when a check in Chrome fails because the Chrome
service is down or out of memory, the check ends at once and the watch says that in plain words.
Upstream shows Playwright's own message, like "Page.evaluate: Target crashed", and can wait up to
five minutes for a page that crashed, with every other page in the queue behind it."""
import asyncio
from urllib.parse import urlsplit

import changedetectionio

PLAIN = 'or set this watch to the plain HTTP client under Edit, Request'
CRASHED = ('Page crashed', 'Target crashed', 'Unable to capture screenshot', 'browser has been closed')


def explain_browser_errors():
    from changedetectionio.content_fetchers import playwright
    from changedetectionio.content_fetchers.exceptions import BrowserConnectError
    upstream_run = playwright.fetcher.run

    async def check_it_answers(self):
        """A stopped Chrome service swallows the connection, and the wait for a free browser is long: ask first."""
        if getattr(self, 'browser_connection_is_custom', False):
            return
        url = urlsplit(self.browser_connection_url)
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(url.hostname, url.port or (443 if url.scheme == 'wss' else 80)), timeout=15)
            writer.close()
        except (OSError, TimeoutError) as e:
            raise BrowserConnectError(
                msg='Chrome is not available: the Chrome service does not answer. Check in Railway that it is running, '
                    f'{PLAIN}. ({str(e) or "no answer in 15 seconds"})') from e

    async def run_until_crash(self, args, kwargs):
        """Returns True when the page crashed, otherwise what upstream does: nothing, or its exception."""
        crashed = []
        watched = None
        task = asyncio.ensure_future(upstream_run(self, *args, **kwargs))
        try:
            while not task.done():
                page = getattr(self, 'page', None)
                if page is not None and page is not watched:
                    page.on('crash', lambda *_: crashed.append(1))
                    watched = page
                await asyncio.wait({task}, timeout=3 if crashed else 0.5)
                if crashed and not task.done():
                    task.cancel()
                    await asyncio.wait({task}, timeout=20)
                    return True
            await task
            return False
        finally:
            if not task.done():
                task.cancel()

    async def run(self, *args, **kwargs):
        detail = ''
        await check_it_answers(self)
        try:
            if not await run_until_crash(self, args, kwargs):
                return
        except Exception as e:
            text = str(e)
            detail = f' ({text.splitlines()[0][:200]})' if text else ''
            if 'connect_over_cdp' in text:
                raise BrowserConnectError(
                    msg='Chrome is not available: the Chrome service did not answer in time. Check in Railway that it is '
                        f'running, {PLAIN}.{detail}') from e
            if not any(t in text for t in CRASHED):
                raise
        raise BrowserConnectError(
            msg='Chrome stopped while it was loading this page, most likely because the Chrome service ran out of '
                f'memory. Large pages need 1 GB: raise the limit of the Chrome service in Railway, {PLAIN}.{detail}')

    playwright.fetcher.run = run


if __name__ == '__main__':
    explain_browser_errors()
    changedetectionio.main()
