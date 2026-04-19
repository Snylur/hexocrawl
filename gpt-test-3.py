# RATINGS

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

INPUT_FILE = "profiles.txt"
OUTPUT_FILE = "ratings.txt"
FAILED_FILE = "failed.txt"

BASE_URL = "https://hexo.did.science/profile/{}"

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
def extract_elo(html):
    # anchor to "ELO Rating", then grab next div value
    match = re.search(
        r'ELO Rating.*?<div[^>]*>\s*(\d+)\s*</div>',
        html,
        re.DOTALL | re.IGNORECASE
    )
    if match:
        return match.group(1)

    return None


def get_data(user_id):
    url = BASE_URL.format(user_id)

    for attempt in range(MAX_RETRIES):
        try:
            res = session.get(url, timeout=TIMEOUT)

            if res.status_code != 200:
                raise Exception(f"Bad status {res.status_code}")

            html = res.text

            elo = extract_elo(html)
            if not elo:
                raise Exception("ELO not found")

            return (user_id, elo)

        except Exception as e:
            print(e)
            if attempt == MAX_RETRIES - 1:
                return ("FAILED", user_id, str(e))

            # exponential backoff
            time.sleep(0.5 * (2 ** attempt))


# ----------------------------
# MAIN
# ----------------------------
def main():
    # load and deduplicate (only take user IDs)
    with open(INPUT_FILE) as f:
        lines = list(set(line.strip().split()[0] for line in f if line.strip()))

    print(f"Total unique profiles: {len(lines)}")

    completed = 0

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [executor.submit(get_data, uid) for uid in lines]

        for future in as_completed(futures):
            result = future.result()
            completed += 1

            # progress
            if completed % 100 == 0:
                print(f"{completed}/{len(lines)} processed")

            # handle failure
            if result[0] == "FAILED":
                _, uid, err = result
                with lock:
                    with open(FAILED_FILE, "a") as f:
                        f.write(f"{uid} | {err}\n")
                continue

            # success
            user_id, elo = result

            with lock:
                with open(OUTPUT_FILE, "a") as f:
                    f.write(f"{user_id} {elo}\n")

    print("Done.")


if __name__ == "__main__":
    main()
