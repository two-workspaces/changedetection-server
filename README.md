# Deploy and Host changedetection.io on Railway

[![Deploy on Railway](https://railway.com/button.svg)](https://railway.com/deploy/changedetection-server?referralCode=sLjDXb&utm_medium=integration&utm_source=button&utm_campaign=changedetection-server)

[changedetection.io](https://github.com/dgtlmoon/changedetection.io) is an open-source monitor for web pages: it checks the pages you list on a schedule, shows exactly what was added or removed, and sends a notification. It can watch a whole page or one part of it, and it can follow prices and stock. This template runs release 0.71.5 with a separate Chrome service for pages that need JavaScript.

## About Hosting changedetection.io

- **Closed from the first second.** On its own, changedetection.io starts without a password. Here a generated one is set before the port opens. Visitors who aren't signed in can't open watches, screenshots, feeds or the API.
- **Chrome included, and private.** Chrome has no public address. It loads one page at a time on a 1 GB service and up to four on larger ones, and the rest wait their turn.
- **Works without Chrome too.** Plain fetching doesn't need it. If Chrome is down or runs out of memory, the watch says so and the other watches carry on.
- **Kept away from private addresses.** Watches, redirects and pages in Chrome can't reach the other services in your project unless you allow it.
- **Everything on a volume.** Watches, history, screenshots and settings survive redeploys, and you stay signed in.
- **A page instead of a crash loop.** If a variable is wrong or the volume is missing, the domain says what to fix.

## Common Use Cases

- Hearing about changes to terms, prices, tenders, job pages or public notices
- Watching for a product to come back in stock or drop in price
- Following pages that have no feed, and reading the changes as RSS
- Noticing when your own site changes by accident

## Dependencies for changedetection.io Hosting

- Chrome (included): [sockpuppetbrowser](https://github.com/dgtlmoon/sockpuppetbrowser), from the makers of changedetection.io

### Deployment Dependencies

- [changedetection.io on GitHub](https://github.com/dgtlmoon/changedetection.io) and its [wiki](https://github.com/dgtlmoon/changedetection.io/wiki)
- [Template source on GitHub](https://github.com/two-workspaces/changedetection-server)

### Implementation Details

**Sign in.** Open the domain of the changedetection.io service and enter `PASSWORD` from its **Variables** tab. There is one password and no user names. To change it, change the variable: that also signs every browser out. After three wrong passwords, an address waits 10 seconds before each further try. Two example watches are there at the start; delete them if you don't want them.

**Choosing how a page is fetched.** New watches use plain fetching, which is quick and light. If a page shows nothing useful that way, open the watch, choose **Edit → Request** and pick **Playwright Chromium/Javascript**.

**Notifications.** Open the bell icon (**Notifications**) to add addresses: Discord, Slack, Telegram, webhooks and many others. For email, [Railway allows outbound SMTP on the Pro plan and up](https://docs.railway.com/networking/outbound-networking); on other plans use a service that sends through a web API.

**Memory and cost.** Measured on Railway:

| Service | At rest | Working |
| --- | --- | --- |
| changedetection.io | 0.11 to 0.19 GB | up to 0.36 GB with 42 watches, six people browsing and Chrome checks running |
| Chrome | about 0.1 GB before the first page, about 0.5 GB afterwards | up to 0.7 GB on a 1 GB service, 0.8 GB without a limit |

Give Chrome 1 GB. With 0.5 GB, five of six well-known sites we tried loaded (Wikipedia, BBC, The Guardian, GitHub, example.com) and Amazon's home page ran out of memory; with 1 GB all six loaded. A check in Chrome took 8 to 50 seconds including the wait. If you only need plain fetching, delete the Chrome service and the variable `PLAYWRIGHT_DRIVER_URL`.

**How Chrome is locked down.** Railway can't give a container the extra rights Chrome's own sandbox asks for, so Chrome runs without that sandbox, as its makers' image does everywhere. It runs without root, in its own service with no passwords or data in it, with a fresh profile for every page. Any service in the same Railway project can use it, so don't add services you don't trust to the project.

**Pages inside your project.** To watch another service over the private network, set `ALLOW_IANA_RESTRICTED_ADDRESSES` to `true` on changedetection.io, and `ALLOW_PRIVATE_ADDRESSES` to `true` on Chrome if Chrome should load it.

**Limits.** Some sites refuse visitors from data centres or show them a different page, and this template does nothing to get around that. Check pages at a reasonable pace and follow their terms. Long pages are captured in pieces, so a fixed header can appear more than once in a screenshot.

**Privacy.** `DISABLE_VERSION_CHECK` is `true`, so no version, ID or number of watches is sent to the makers. You then have to look for new versions yourself. The optional AI features stay off until you add your own key.

**Custom domain.** Add it to the changedetection.io service and set `BASE_URL` to the new address, so links in notifications are right.

**Backups.** Turn on [volume backups](https://docs.railway.com/volumes/backups), and take one before you accept an update of this template. The app's own **Backups** page makes a file you can download.

## Why Deploy changedetection.io on Railway?

Railway gives it an HTTPS address, a private network between the app and Chrome, and storage that outlives a redeploy. There is no price per page watched: you pay for the memory, processor time, traffic and storage the two services use.

This is an independent community template, not affiliated with or endorsed by the makers of changedetection.io. The wrapper is MIT licensed; changedetection.io is licensed under Apache 2.0, and its name and logo belong to their owners.
