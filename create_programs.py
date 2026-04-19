code = r"""
import re
import requests
from datetime import datetime, timedelta, timezone
K = INSERT_K_VALUE # 39 to 66

seed = 1770000518055 + K * 100000000

UUID_PATTERN = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"

def get_uuid(t=2000000000000):
    url = f"https://hexo.did.science/games?at={t}&page=1"
    html = requests.get(url).text

    matches = re.findall(UUID_PATTERN, html)

    # deduplicate while preserving order
    seen = set()
    uuids = []
    for m in matches:
        if m not in seen:
            seen.add(m)
            uuids.append(m)

    return uuids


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


def get_unix_upper_from_latest(last):
    url = f"https://hexo.did.science/games/{last}"

    html = requests.get(url).text

    time_str = extract_time_string(html)
    if not time_str:
        return 0

    unix_upper = parse_utc_to_unix_upper(time_str)

    return unix_upper * 1000

total = 0
if __name__ == "__main__":
    new = []
    t = seed
    while True:
        uuids = get_uuid(t)
        flag = False
        for last in uuids:
            if last not in new:
                total += 1
                print(last, total)
                new.append(last)
                flag += True
        if not flag: break
        t = get_unix_upper_from_latest(last)
        if t < 1770000518055 + (K - 1) * 100000000: break
    with open(f'../log/log_{K}.txt', 'w') as f:
        f.write('\n'.join(new))
"""

for k in range(39, 67):
    with open(f'programs/program_{k}.py', 'w') as f:
        f.write(code.replace("INSERT_K_VALUE", str(k)))
