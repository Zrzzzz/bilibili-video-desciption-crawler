from __future__ import annotations

import csv
import html
import json
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from hashlib import md5
from pathlib import Path
from typing import Any, Iterable, Mapping
from urllib.parse import urlparse, urlencode
from zoneinfo import ZoneInfo

from playwright.sync_api import APIRequestContext, BrowserContext, Page, Playwright

LOGIN_URL = "https://passport.bilibili.com/login"
NAV_API_URL = "https://api.bilibili.com/x/web-interface/nav"
VIDEO_LIST_API_URL = "https://api.bilibili.com/x/space/wbi/arc/search"
SPACE_VIDEO_URL_TEMPLATE = "https://space.bilibili.com/{mid}/upload/video"
SHANGHAI_TZ = ZoneInfo("Asia/Shanghai")
MIXIN_KEY_ENC_TAB = [
    46,
    47,
    18,
    2,
    53,
    8,
    23,
    32,
    15,
    50,
    10,
    31,
    58,
    3,
    45,
    35,
    27,
    43,
    5,
    49,
    33,
    9,
    42,
    19,
    29,
    28,
    14,
    39,
    12,
    38,
    41,
    13,
    37,
    48,
    7,
    16,
    24,
    55,
    40,
    61,
    26,
    17,
    0,
    1,
    60,
    51,
    30,
    4,
    22,
    25,
    54,
    21,
    56,
    59,
    6,
    63,
    57,
    62,
    11,
    36,
    20,
    34,
    44,
    52,
]
WBI_FILTER_TABLE = str.maketrans("", "", "!'()*")


@dataclass(slots=True)
class VideoRecord:
    mid: str
    bvid: str
    title: str
    description: str
    publish_time: str
    length: str
    url: str


def mixin_wbi_key(img_key: str, sub_key: str) -> str:
    raw = img_key + sub_key
    return "".join(raw[index] for index in MIXIN_KEY_ENC_TAB)[:32]


def sign_wbi_params(
    params: Mapping[str, Any],
    img_key: str,
    sub_key: str,
    *,
    timestamp: int | None = None,
) -> dict[str, str]:
    wts = str(timestamp or int(time.time()))
    cleaned = {
        key: str(value).translate(WBI_FILTER_TABLE)
        for key, value in sorted(params.items())
        if value is not None
    }
    cleaned["wts"] = wts
    query = urlencode(sorted(cleaned.items()))
    cleaned["w_rid"] = md5(f"{query}{mixin_wbi_key(img_key, sub_key)}".encode("utf-8")).hexdigest()
    return cleaned


def write_json(path: Path, records: Iterable[VideoRecord]) -> None:
    items = [asdict(record) for record in records]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def write_csv(path: Path, records: Iterable[VideoRecord]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(VideoRecord.__dataclass_fields__)

    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            writer.writerow(asdict(record))


def export_records(records: list[VideoRecord], output_base: Path, output_format: str) -> list[Path]:
    base_path = output_base if output_base.suffix == "" else output_base.with_suffix("")
    outputs: list[Path] = []

    if output_format in {"json", "both"}:
        json_path = output_base if output_base.suffix == ".json" else base_path.with_suffix(".json")
        write_json(json_path, records)
        outputs.append(json_path)

    if output_format in {"csv", "both"}:
        csv_path = output_base if output_base.suffix == ".csv" else base_path.with_suffix(".csv")
        write_csv(csv_path, records)
        outputs.append(csv_path)

    return outputs


def format_publish_time(timestamp: Any) -> str:
    try:
        value = int(timestamp)
    except (TypeError, ValueError):
        return ""

    return datetime.fromtimestamp(value, tz=SHANGHAI_TZ).isoformat(timespec="seconds")


def video_url_from_item(item: Mapping[str, Any]) -> str:
    bvid = str(item.get("bvid") or "").strip()
    if bvid:
        return f"https://www.bilibili.com/video/{bvid}"

    aid = item.get("aid")
    return f"https://www.bilibili.com/video/av{aid}" if aid else ""


def normalize_video_item(mid: str, item: Mapping[str, Any]) -> VideoRecord:
    return VideoRecord(
        mid=mid,
        bvid=str(item.get("bvid") or ""),
        title=html.unescape(str(item.get("title") or "")).strip(),
        description=html.unescape(str(item.get("description") or item.get("desc") or "")).strip(),
        publish_time=format_publish_time(item.get("created")),
        length=str(item.get("length") or ""),
        url=video_url_from_item(item),
    )


def has_login_cookies(context: BrowserContext) -> bool:
    cookie_names = {cookie["name"] for cookie in context.cookies()}
    return {"SESSDATA", "DedeUserID"}.issubset(cookie_names)


def ensure_logged_in(
    context: BrowserContext,
    page: Page,
    *,
    timeout_seconds: int,
    headless: bool,
) -> None:
    if has_login_cookies(context):
        return

    if headless:
        raise RuntimeError("No saved login session found. Disable --headless for QR code login.")

    print("No saved Bilibili login found. Opening login page for QR scan...")
    page.goto(LOGIN_URL, wait_until="domcontentloaded")
    deadline = time.time() + timeout_seconds

    while time.time() < deadline:
        if has_login_cookies(context):
            print("Login detected. Continuing crawl...")
            return
        page.wait_for_timeout(1000)

    raise TimeoutError(f"Timed out after {timeout_seconds} seconds waiting for QR login.")


def extract_wbi_keys(nav_payload: Mapping[str, Any]) -> tuple[str, str]:
    data = nav_payload.get("data") or {}
    wbi_img = data.get("wbi_img") or {}
    img_path = urlparse(str(wbi_img.get("img_url") or "")).path
    sub_path = urlparse(str(wbi_img.get("sub_url") or "")).path
    img_key = Path(img_path).stem
    sub_key = Path(sub_path).stem

    if not img_key or not sub_key:
        raise RuntimeError("Could not extract WBI keys from nav response.")

    return img_key, sub_key


def fetch_wbi_keys(api_context: APIRequestContext) -> tuple[str, str]:
    response = api_context.get(NAV_API_URL)
    if not response.ok:
        raise RuntimeError(f"Failed to fetch nav data: HTTP {response.status}")

    payload = response.json()
    if payload.get("code") != 0:
        raise RuntimeError(f"Failed to fetch WBI keys: {payload}")

    return extract_wbi_keys(payload)


def fetch_video_page(
    api_context: APIRequestContext,
    *,
    mid: str,
    img_key: str,
    sub_key: str,
    page_number: int,
    page_size: int,
) -> Mapping[str, Any]:
    signed_params = sign_wbi_params(
        {
            "mid": mid,
            "pn": page_number,
            "ps": page_size,
            "tid": 0,
            "keyword": "",
            "order": "pubdate",
            "platform": "web",
            "web_location": "1550101",
        },
        img_key,
        sub_key,
    )
    response = api_context.get(VIDEO_LIST_API_URL, params=signed_params)
    if not response.ok:
        raise RuntimeError(f"Failed to fetch video page {page_number}: HTTP {response.status}")

    payload = response.json()
    if payload.get("code") != 0:
        raise RuntimeError(f"Failed to fetch video page {page_number}: {payload}")

    return payload.get("data") or {}


def extract_video_items(page_payload: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    list_payload = page_payload.get("list") or {}
    raw_items = list_payload.get("vlist") or []
    return [item for item in raw_items if isinstance(item, Mapping)]


def fetch_all_video_records(
    api_context: APIRequestContext,
    *,
    mid: str,
    img_key: str,
    sub_key: str,
    page_size: int,
) -> list[VideoRecord]:
    first_page = fetch_video_page(
        api_context,
        mid=mid,
        img_key=img_key,
        sub_key=sub_key,
        page_number=1,
        page_size=page_size,
    )
    page_info = first_page.get("page") or {}
    total_count = int(page_info.get("count") or 0)
    total_pages = max(1, (total_count + page_size - 1) // page_size) if total_count else 1

    records: list[VideoRecord] = []
    seen_urls: set[str] = set()

    for item in extract_video_items(first_page):
        record = normalize_video_item(mid, item)
        if record.url not in seen_urls:
            records.append(record)
            seen_urls.add(record.url)

    for page_number in range(2, total_pages + 1):
        payload = fetch_video_page(
            api_context,
            mid=mid,
            img_key=img_key,
            sub_key=sub_key,
            page_number=page_number,
            page_size=page_size,
        )
        for item in extract_video_items(payload):
            record = normalize_video_item(mid, item)
            if record.url not in seen_urls:
                records.append(record)
                seen_urls.add(record.url)

    return records


def crawl_creator_videos(
    playwright: Playwright,
    *,
    mid: str,
    user_data_dir: Path,
    headless: bool,
    login_timeout_seconds: int,
    page_size: int,
) -> list[VideoRecord]:
    user_data_dir.mkdir(parents=True, exist_ok=True)
    context = playwright.chromium.launch_persistent_context(
        str(user_data_dir),
        headless=headless,
        args=["--disable-blink-features=AutomationControlled"],
        viewport={"width": 1440, "height": 900},
    )

    try:
        page = context.pages[0] if context.pages else context.new_page()
        ensure_logged_in(
            context,
            page,
            timeout_seconds=login_timeout_seconds,
            headless=headless,
        )
        target_url = SPACE_VIDEO_URL_TEMPLATE.format(mid=mid)
        page.goto(target_url, wait_until="domcontentloaded")
        browser_user_agent = page.evaluate("() => navigator.userAgent")

        api_context = playwright.request.new_context(
            storage_state=context.storage_state(),
            extra_http_headers={
                "Referer": target_url,
                "User-Agent": str(browser_user_agent),
            },
        )

        try:
            img_key, sub_key = fetch_wbi_keys(api_context)
            return fetch_all_video_records(
                api_context,
                mid=mid,
                img_key=img_key,
                sub_key=sub_key,
                page_size=page_size,
            )
        finally:
            api_context.dispose()
    finally:
        context.close()
