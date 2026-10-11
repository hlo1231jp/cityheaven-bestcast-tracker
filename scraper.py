"""巡回対象ページから「最高キャスト選出人数」を取得し、data/results.csv に追記する。"""
import csv
import re
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent
TARGETS_FILE = BASE_DIR / "targets.csv"
RESULTS_FILE = BASE_DIR / "data" / "results.csv"

MOBILE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
    )
}

COUNT_PATTERN = re.compile(
    r'bestcast-count-banner_txt">現在、<span class="bold">(\d+)人</span>以上から最高キャストに選ばれています'
)
TITLE_PATTERN = re.compile(r"<title>(.*?)</title>", re.DOTALL)

JST = timezone(timedelta(hours=9))


def fetch(url: str) -> str:
    res = requests.get(url, headers=MOBILE_HEADERS, timeout=20)
    res.raise_for_status()
    res.encoding = "utf-8"  # ヘッダーにcharsetが無く自動判定(chardet)が誤判定するため固定
    return res.text


def parse(html: str):
    count_match = COUNT_PATTERN.search(html)
    count = int(count_match.group(1)) if count_match else None

    title_match = TITLE_PATTERN.search(html)
    title = title_match.group(1).strip() if title_match else ""

    return count, title


def load_targets():
    with TARGETS_FILE.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def append_results(rows):
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    is_new = not RESULTS_FILE.exists()
    with RESULTS_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["checked_at", "label", "title", "url", "count"])
        if is_new:
            writer.writeheader()
        writer.writerows(rows)


def main():
    targets = load_targets()
    rows = []
    for target in targets:
        url = target["url"]
        label = target.get("label", "")
        try:
            html = fetch(url)
            count, title = parse(html)
        except requests.RequestException as e:
            print(f"[ERROR] {label} ({url}): {e}", file=sys.stderr)
            continue

        checked_at = datetime.now(JST).strftime("%Y-%m-%d %H:%M:%S")
        rows.append(
            {
                "checked_at": checked_at,
                "label": label,
                "title": title,
                "url": url,
                "count": count if count is not None else "",
            }
        )
        print(f"{checked_at} {label}: count={count}")
        time.sleep(1)  # 連続アクセスを避けるためのインターバル

    if rows:
        append_results(rows)


if __name__ == "__main__":
    main()
