"""Closes the page that is about to use up the service's memory. Without this, a page that is too
large can stall the whole service for a minute before the kernel steps in, and every other watch
waits. changedetection.io then says on the watch what happened. It acts early, at 70%: the rest is
Chrome's own program code, and once that has to be read from disk again nothing moves any more."""
import os
import signal
import sys
import time

CG = '/sys/fs/cgroup/'


def read(name):
    with open(CG + name) as f:
        return f.read()


def stalled():
    """Share of the last 10 seconds in which every process waited for memory."""
    try:
        full = next(line for line in read('memory.pressure').splitlines() if line.startswith('full'))
        return float(full.split('avg10=')[1].split()[0])
    except (OSError, StopIteration, IndexError, ValueError):
        return 0.0


def in_use():
    stat = dict(line.split() for line in read('memory.stat').splitlines())
    return int(stat['anon']) + int(stat['shmem'])


def largest_page():
    found = (0, 0)
    for pid in filter(str.isdigit, os.listdir('/proc')):
        try:
            with open(f'/proc/{pid}/cmdline', 'rb') as f:
                if b'--type=renderer' not in f.read():
                    continue
            with open(f'/proc/{pid}/statm') as f:
                found = max(found, (int(f.read().split()[1]), int(pid)))
        except OSError:
            continue
    return found[1], found[0] * os.sysconf('SC_PAGE_SIZE') >> 20


try:
    limit = int(read('memory.max'))
except (OSError, ValueError):
    sys.exit()  # no limit to go by
strikes = 0
while True:
    time.sleep(0.5)
    try:
        used, pressure = in_use(), stalled()
    except (OSError, ValueError, KeyError):
        continue
    strikes = strikes + 1 if used > 0.7 * limit or pressure > 25 else 0
    if strikes < 2:
        continue
    pid, mb = largest_page()
    if pid:
        print(f'railway: closing a page of {mb} MB, the service is running out of memory ({used >> 20} of {limit >> 20} MB in use, '
              f'{pressure:.0f}% stalled). Large pages need a larger limit.', flush=True)
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        time.sleep(4)
    strikes = 0
