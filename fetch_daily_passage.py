#!/usr/bin/env python3
"""매일성경 오늘 페이지에서 본문 범위만 추출해 daily-passages.json에 날짜별로 저장.

가져오는 것: 본문 범위(성경 책+장:절 참조, 예: 이사야 43:1-13)만.
가져오지 않는 것: 본문 내용, 해설, 말씀 제목, 찬송가 번호.
본문 범위는 사실 정보(참조)이므로, 제목·본문·해설은 의도적으로 추출하지 않음.

사용법: 저장소 루트에서 실행. daily-passages.json이 없으면 새로 만들고,
있으면 해당 날짜 항목만 추가/갱신함. 변경이 없으면 파일을 건드리지 않음.
"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

SU_URL = "https://sum.su.or.kr:8888/bible/today"
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
DATA_FILE = "daily-passages.json"


def fetch():
    """매일성경 오늘 페이지를 가져옴. urllib이 안 되는 환경이면 curl로 재시도."""
    req = urllib.request.Request(SU_URL, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", errors="replace")
    except Exception as e:
        print(f"urllib 실패({e}), curl로 재시도", file=sys.stderr)
    import subprocess
    out = subprocess.run(
        ["curl", "-s", "-A", UA, "--max-time", "30", SU_URL],
        capture_output=True, timeout=40)
    if out.returncode != 0 or not out.stdout:
        raise RuntimeError(f"curl로도 페이지를 가져오지 못함 (rc={out.returncode})")
    return out.stdout.decode("utf-8", errors="replace")


def norm_ref(book, start, end):
    """'이사야 43:1' + end '43:13' -> '이사야 43:1-13' (같은 장이면 장 생략)."""
    if not end:
        return f"{book} {start}"
    sc, _sv = start.split(":")
    if ":" in end:
        ec, ev = end.split(":")
        if ec == sc:
            return f"{book} {start}-{ev}"
        return f"{book} {start}-{end}"
    return f"{book} {start}-{end}"


def extract(html):
    dm = re.search(r"매일성경\s*(\d{4})\.(\d{2})\.(\d{2})", html)
    if not dm:
        raise ValueError("페이지에서 날짜(매일성경 YYYY.MM.DD)를 찾지 못함")
    date_key = f"{dm.group(1)}-{dm.group(2)}-{dm.group(3)}"
    refs = re.findall(
        r"본문\s*:\s*([가-힣]+)(?:\([A-Za-z ]+\))?\s*(\d+:\d+)(?:\s*-\s*(\d+:\d+|\d+))?",
        html,
    )
    if not refs:
        raise ValueError("페이지에서 본문 범위를 찾지 못함")
    norm = sorted({norm_ref(book, start, end) for book, start, end in refs})
    if len(norm) != 1:
        raise ValueError(f"본문 범위가 여러 개로 다름: {norm}")
    return date_key, norm[0]


def main():
    html = fetch()
    date_key, ref = extract(html)
    kst = timezone(timedelta(hours=9))
    today = datetime.now(kst).strftime("%Y-%m-%d")
    try:
        page_d = datetime.strptime(date_key, "%Y-%m-%d")
        today_d = datetime.strptime(today, "%Y-%m-%d")
        if abs((page_d - today_d).days) > 1:
            print(f"경고: 페이지 날짜({date_key})가 오늘(KST {today})과 1일 이상 차이남",
                  file=sys.stderr)
    except ValueError:
        pass
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        data = {}
    if data.get(date_key) == ref:
        print(f"변경 없음: {date_key} = {ref}")
        return
    data[date_key] = ref
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    print(f"저장: {date_key} = {ref}")


if __name__ == "__main__":
    main()
