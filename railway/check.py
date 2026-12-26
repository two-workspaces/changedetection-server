"""Checks the wrapper runs before changedetection.io starts.

  check.py vars       exit 0, or 2 with "TITLE\\nBODY" for the notice page
  check.py password   prints the salted password for SALTED_PASS. It is kept on the volume, because
                      a new salt would sign every browser out at each start.
"""
import base64
import hashlib
import hmac
import os
import secrets
import sys
import urllib.parse
import zoneinfo

KEPT = '/datastore/.railway-login'


def fail(title, body):
    print(title)
    print(body)
    sys.exit(2)


def env(name):
    return os.environ.get(name, '')


def check_vars():
    password = env('PASSWORD')
    if password != password.strip():
        fail('PASSWORD starts or ends with a space',
             'Remove the space or line break around the value of PASSWORD, then redeploy.')
    if len(password) < 10:
        fail('PASSWORD is too short' if password else 'PASSWORD is empty',
             f'PASSWORD has {len(password)} characters and needs at least 10. Without it anybody could open '
             'your watches, so changedetection.io stays off. Restore the generated password or set a longer '
             'one, then redeploy.')
    base = urllib.parse.urlsplit(env('BASE_URL'))
    if env('BASE_URL') not in ('', 'https://') and (base.scheme not in ('http', 'https') or not base.netloc):
        fail('BASE_URL is not a web address',
             f'BASE_URL is "{env("BASE_URL")}". Set the full address people open, like https://watch.example.com, '
             'then redeploy. It is used for the links in notifications.')
    driver = env('PLAYWRIGHT_DRIVER_URL')
    if driver:
        try:
            url = urllib.parse.urlsplit(driver)
            ok = url.scheme in ('ws', 'wss') and url.hostname and (url.port or True)
        except ValueError:
            ok = False
        if not ok:
            fail('PLAYWRIGHT_DRIVER_URL is not a browser address',
                 'PLAYWRIGHT_DRIVER_URL must look like ws://chrome.railway.internal:3000, the private address of the '
                 'Chrome service. Restore the value the template set, or delete the variable to work without Chrome, '
                 'then redeploy.')
    if env('TZ'):
        try:
            zoneinfo.ZoneInfo(env('TZ'))
        except (ValueError, OSError, zoneinfo.ZoneInfoNotFoundError):
            fail('TZ is not a time zone', f'TZ is "{env("TZ")}". Set a name like UTC or Europe/Berlin, then redeploy.')
    for name in ('FETCH_WORKERS', 'MINIMUM_SECONDS_RECHECK_TIME', 'PAGE_WATCH_LIMIT'):
        if env(name) and not env(name).isdigit():
            fail(f'{name} is not a number', f'{name} is "{env(name)}". Set a whole number or delete it, then redeploy.')
    for name in ('DISABLE_VERSION_CHECK', 'ALLOW_IANA_RESTRICTED_ADDRESSES', 'ALLOW_FILE_URI', 'LLM_FEATURES_DISABLED',
                 'FORCE_FSYNC_DATA_IS_CRITICAL'):
        if env(name) and env(name).lower() not in ('true', 'false', 'yes', 'no', '1', '0', 'on', 'off'):
            fail(f'{name} is neither true nor false', f'{name} is "{env(name)}". Set true or false, then redeploy.')


def salted(password, salt):
    # the same as changedetectionio/forms.py does when a password is set on the settings page
    return base64.b64encode(salt + hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000)).decode()


def print_password():
    password = env('PASSWORD')
    try:
        with open(KEPT) as f:
            kept = f.read().strip()
        if hmac.compare_digest(kept, salted(password, base64.b64decode(kept)[:32])):
            print(kept)
            return
    except (OSError, ValueError):
        pass
    new = salted(password, secrets.token_bytes(32))
    fd = os.open(KEPT + '.tmp', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        f.write(new)
        f.flush()
        os.fsync(f.fileno())
    os.replace(KEPT + '.tmp', KEPT)
    print(new)


if __name__ == '__main__':
    {'vars': check_vars, 'password': print_password}[sys.argv[1]]()
