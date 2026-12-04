#!/usr/bin/env python3
"""청매묵상 앱용 인스타그램 최신 글 가져오기 (v37).

Instagram API(Instagram 로그인 방식)에서 @Reformed._ 계정의 최신 글
최대 12개를 가져와 repo 루트의 instagram-feed.json으로 씁니다.
토큰은 환경변수 IG_ACCESS_TOKEN으로만 받고, 어떤 경우에도 토큰을
출력하지 않습니다(에러 메시지 포함). 내용이 바뀌었을 때만 파일을 씁니다.

사용법:  IG_ACCESS_TOKEN=<토큰> python3 scripts/fetch_instagram_feed.py
종료 코드: 성공 0, 토큰 없음 / API 에러 / 네트워크 에러 시 0이 아닌 값.
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ACCOUNT = "Reformed._"
LIMIT = 12
API_URL = "https://graph.instagram.com/me/media"

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(HERE, "..", "instagram-feed.json")


def fail(msg):
    print("fetch_instagram_feed: " + msg, file=sys.stderr)
    sys.exit(1)


def main():
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token:
        fail("IG_ACCESS_TOKEN 환경변수가 없습니다.")

    query = urllib.parse.urlencode({
        "fields": "id,caption,media_type,media_url,permalink,thumbnail_url,timestamp",
        "limit": LIMIT,
        "access_token": token,
    })
    req = urllib.request.Request(API_URL + "?" + query, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as e:
        # 상태 코드와 본문만 보여주고, 요청 URL(토큰 포함)은 절대 출력하지 않습니다.
        try:
            body = e.read().decode("utf-8", "replace")[:500]
        except Exception:
            body = ""
        fail("Instagram API HTTP %s: %s" % (e.code, body))
    except urllib.error.URLError as e:
        fail("Instagram API 요청 실패: %s" % e.reason)
    except Exception as e:  # noqa: BLE001 - 어떤 예외든 워크플로우 실패로 보여야 합니다.
        fail("Instagram API 요청 실패: %s" % e)

    try:
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        fail("Instagram API 응답을 JSON으로 읽을 수 없습니다.")

    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        err = data.get("error", {}) if isinstance(data, dict) else {}
        fail("Instagram API 응답 형식이 예상과 다릅니다: %s"
             % (err.get("message", "data 필드 없음") if isinstance(err, dict) else "data 필드 없음"))

    posts = []
    for item in data["data"]:
        if not isinstance(item, dict):
            continue
        media_type = item.get("media_type", "")
        if media_type == "VIDEO":
            image_url = item.get("thumbnail_url") or ""
        elif media_type in ("IMAGE", "CAROUSEL_ALBUM"):
            image_url = item.get("media_url") or ""
        else:
            image_url = item.get("media_url") or item.get("thumbnail_url") or ""
        permalink = item.get("permalink") or ""
        if not image_url or not permalink:
            continue
        posts.append({
            "id": item.get("id", ""),
            "caption": item.get("caption") or "",
            "media_type": media_type,
            "image_url": image_url,
            "permalink": permalink,
            "timestamp": item.get("timestamp") or "",
        })

    out = {
        "fetched_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "account": ACCOUNT,
        "posts": posts,
    }
    new_text = json.dumps(out, ensure_ascii=False, indent=2) + "\n"

    if os.path.exists(OUT_PATH):
        with open(OUT_PATH, "r", encoding="utf-8") as f:
            old_text = f.read()
        # fetched_at만 다르고 글 목록이 같으면 파일은 그대로 둡니다.
        try:
            old = json.loads(old_text)
            if isinstance(old, dict) and old.get("posts") == posts and old.get("account") == ACCOUNT:
                print("instagram-feed.json: 변경 없음 (%d개 글)" % len(posts))
                return 0
        except ValueError:
            pass

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(new_text)
    print("instagram-feed.json: %d개 글 저장" % len(posts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
