import requests
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ----------------------------
# CONFIG
# ----------------------------
MAX_WORKERS = 50
TIMEOUT = 10

INPUT_FILE = "results.txt"
OUTPUT_FILE = "profiles.txt"

# ----------------------------
# SESSION (with retries)
# ----------------------------
def create_session():
    retry = Retry(
        total=20,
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
# CACHE
# ----------------------------
cache = {}

# ----------------------------
# EXTRACT USERNAME
# ----------------------------
def get_username(pid):
    if pid in cache:
        return cache[pid]

    url = f"https://hexo.did.science/profile/{pid}"

    try:
        res = session.get(url, timeout=TIMEOUT)
        html = res.text

        match = re.search(
            r'<h2[^>]*class="[^"]*mt-4[^"]*"[^>]*>(.*?)</h2>',
            html
        )

        username = match.group(1).strip() if match else None
        # elo = match2.group(1).strip() if match else None
        cache[pid] = username
        return username

    except:
        cache[pid] = None
        return None

# ----------------------------
# LOAD PROFILE IDS
# ----------------------------
def load_profiles():
    ids = set()

    with open(INPUT_FILE) as f:
        for line in f:
            parts = line.split()

            # format: game_id p1 e1 p2 e2 t
            if len(parts) >= 6:
                p1 = parts[1].split("(")[0]
                p2 = parts[3].split("(")[0]
                ids.add(p1)
                ids.add(p2)

    return list(ids)

# ----------------------------
# MAIN
# ----------------------------
def main():
    profile_ids = load_profiles()
    print(f"Unique profiles: {len(profile_ids)}")

    results = {}

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(get_username, pid): pid for pid in profile_ids}

        for i, future in enumerate(as_completed(futures), 1):
            pid = futures[future]
            username = future.result()
            results[pid] = username

            if i % 100 == 0:
                print(f"{i}/{len(profile_ids)} done")

    with open(OUTPUT_FILE, "w") as f:
        for pid, info in results.items():
            f.write(f"{pid} {info}\n")

    print("Done.")
    print(f"Cached: {len(cache)}")


if __name__ == "__main__":
    main()
