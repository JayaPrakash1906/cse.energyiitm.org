"""Refresh the homepage LinkedIn list from the public company posts page.

Reads https://www.linkedin.com/company/cil-centre-for-sustainable-energy/posts/
and writes site/linkedin-feed.json. The homepage loads that file, so a new
LinkedIn post shows up after this script runs. No post text is typed by hand.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import urllib.request
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path

PAGE = "https://www.linkedin.com/company/cil-centre-for-sustainable-energy/posts/?feedView=all"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site" / "linkedin-feed.json"
LIVE = Path("/var/www/cil-cse/linkedin-feed.json")
IST = timezone(timedelta(hours=5, minutes=30))
KEEP = 3


def fetch_page() -> str:
    request = urllib.request.Request(
        PAGE,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (compatible; CIL-CSE-website/1.0; "
                "+https://cse.energyiitm.org/)"
            )
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", "replace")


def plain_text(fragment: str) -> str:
    text = re.sub(r"<br\s*/?>", " ", fragment, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = unescape(text).replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def short_text(text: str) -> str:
    protected = re.sub(r"\b(Mr|Mrs|Ms|Dr|Prof|St|No)\.", r"\1§", text)
    sentence = re.split(r"(?<=[.!])\s+", protected, maxsplit=1)[0].replace("§", ".")
    chosen = sentence.strip() or text
    if len(chosen) > 220:
        chosen = chosen[:217].rsplit(" ", 1)[0].rstrip(".,;:") + "..."
    return chosen


def posted_on(activity_id: str) -> str:
    moment = datetime.fromtimestamp((int(activity_id) >> 22) / 1000, tz=timezone.utc).astimezone(IST)
    return f"{moment.day} {moment.strftime('%b %Y')}"


def post_url(page: str, activity_id: str) -> str:
    match = re.search(
        r"https://www\.linkedin\.com/posts/[^\s\"'<]*" + re.escape(activity_id) + r"[^\s\"'<]*",
        page,
    )
    if match:
        return match.group(0).replace("&amp;", "&")
    return f"https://www.linkedin.com/feed/update/urn:li:activity:{activity_id}"


def read_posts(page: str) -> list[dict]:
    posts = []
    seen = set()
    parts = page.split('data-activity-urn="urn:li:activity:')
    for part in parts[1:]:
        activity_id = part.split('"', 1)[0]
        if not activity_id.isdigit() or activity_id in seen:
            continue
        seen.add(activity_id)
        commentary = re.search(
            r'data-test-id="main-feed-activity-card__commentary"[^>]*>(.*?)</p>',
            part,
            re.S,
        )
        if not commentary:
            continue
        text = short_text(plain_text(commentary.group(1)))
        if not text:
            continue
        posts.append(
            {
                "date": posted_on(activity_id),
                "text": text,
                "url": post_url(page, activity_id),
            }
        )
        if len(posts) == KEEP:
            break
    if not posts:
        raise SystemExit("No posts found on the LinkedIn company page.")
    return posts


def publish(payload: dict) -> None:
    body = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(body, encoding="utf-8")
    if LIVE.parent.is_dir():
        shutil.copyfile(OUT, LIVE)
        subprocess.run(
            ["chown", "nginx:nginx", str(LIVE)],
            check=False,
            capture_output=True,
        )
        subprocess.run(
            ["chcon", "-t", "httpd_sys_content_t", str(LIVE)],
            check=False,
            capture_output=True,
        )


def main() -> None:
    posts = read_posts(fetch_page())
    publish(
        {
            "source": PAGE,
            "updated": datetime.now(IST).isoformat(timespec="seconds"),
            "posts": posts,
        }
    )
    print(f"Wrote {len(posts)} posts to {OUT}")


if __name__ == "__main__":
    main()
