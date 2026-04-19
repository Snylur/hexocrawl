# GAMES

from datetime import datetime, timedelta, timezone
import requests
import re
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ----------------------------
# CONFIG
# ----------------------------
MAX_WORKERS = 50
MAX_RETRIES = 20
TIMEOUT = 10

INPUT_FILE = "compiled.txt"
OUTPUT_FILE = "results.txt"
FAILED_FILE = "failed.txt"

lock = threading.Lock()


# ----------------------------
# SESSION WITH RETRIES
# ----------------------------
def create_session():
    retry = Retry(
        total=MAX_RETRIES,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )

    adapter = HTTPAdapter(max_retries=retry)

    session = requests.Session()
    session.mount("http://", adapter)
    session.mount("https://", adapter)

    return session


session = create_session()


# ----------------------------
# FETCH FUNCTION (NO GIVE-UP)
# ----------------------------
def extract_time_string(html):
    # Try both known formats
    patterns = [
        r'<div class="mt-1 text-sm text-white">(.*?)</div>',
    ]

    for pattern in patterns:
        match = re.search(pattern, html)
        if match:
            return match.group(1)

    return None


def parse_utc_to_unix_upper(time_str):
    formats = [
        "%b %d, %Y at %I:%M:%S %p",  # Apr 18, 2026 at 3:48:22 PM
        "%d %b %Y, %H:%M:%S",        # 18 Apr 2026, 06:05:53
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(time_str, fmt)

            # IMPORTANT: mark as UTC
            dt = dt.replace(tzinfo=timezone.utc)

            # add 1 second upper bound
            dt_upper = dt + timedelta(seconds=1)

            return int(dt_upper.timestamp())
        except ValueError:
            continue

    raise ValueError(f"Unknown time format: {time_str}")


def get_unix_upper_from_latest(html):
    time_str = extract_time_string(html)
    if not time_str:
        return 0

    unix_upper = parse_utc_to_unix_upper(time_str)

    return unix_upper * 1000


def get_data(game_id):
    url = f"https://hexo.did.science/games/{game_id}"

    for attempt in range(MAX_RETRIES):
        try:
            res = session.get(url, timeout=TIMEOUT)

            if res.status_code != 200:
                raise Exception(f"Bad status {res.status_code}")

            html = res.text

            # quick filter
            if "Game Type" not in html or "Rated" not in html:
                return None  # not rated → skip (not a failure)

            # extract profile IDs
            ids = re.findall(r'/profile/([a-f0-9]{24})', html)
            if len(ids) < 2:
                raise Exception("Not enough profile IDs")

            # extract ELOs
            elos = re.findall(r'(\d+)\s*(?:<!--\s*-->\s*)+ELO', html)
            if len(elos) < 2:
                raise Exception("Not enough ELOs")

            id1, id2 = ids[:2]
            r1, r2 = elos[:2]

            return (game_id, id1, r1, id2, r2, get_unix_upper_from_latest(html))

        except Exception as e:
            print(e)
            if attempt == MAX_RETRIES - 1:
                return ("FAILED", game_id, str(e))

            # exponential backoff
            time.sleep(0.5 * (2 ** attempt))


# ----------------------------
# MAIN
# ----------------------------
def main():
    # load and deduplicate
    with open(INPUT_FILE) as f:
        lines = list(set(f.read().split()))

    print(f"Total unique games: {len(lines)}")

    seen = set()
    completed = 0

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [executor.submit(get_data, gid) for gid in lines]

        for future in as_completed(futures):
            result = future.result()
            completed += 1

            # progress
            if completed % 100 == 0:
                print(f"{completed}/{len(lines)} processed")

            if result is None:
                continue

            # handle failure
            if result[0] == "FAILED":
                _, gid, err = result
                with lock:
                    with open(FAILED_FILE, "a") as f:
                        f.write(f"{gid} | {err}\n")
                continue

            # success
            game_id, id1, r1, id2, r2, unixt = result

            with lock:
                # write result
                with open(OUTPUT_FILE, "a") as f:
                    f.write(f"{game_id} {id1} {r1} {id2} {r2} {unixt}\n")

                # track unique players
                seen.add(id1)
                seen.add(id2)

    print("Done.")
    print(f"Unique players seen: {len(seen)}")


if __name__ == "__main__":
    main()
