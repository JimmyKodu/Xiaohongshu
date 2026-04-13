#!/usr/bin/env python3
"""
小红书用户注册时间查询工具
Query Xiaohongshu user registration time by their 小红书号 (RedId)

Usage:
    python xhs_registration_time.py <小红书号>
    python xhs_registration_time.py 123456789

The script queries the Xiaohongshu API to get the user's internal UID,
then decodes the registration time from the MongoDB ObjectID-formatted UID.

Authentication: Place your Xiaohongshu cookies in cookies.json
"""

import sys
import json
import datetime
import argparse

import requests


# ---------------------------------------------------------------------------
# UID / MongoDB ObjectID timestamp decoding
# ---------------------------------------------------------------------------

def decode_uid_timestamp(uid: str) -> datetime.datetime:
    """
    Decode the registration time from a Xiaohongshu internal UID.

    Xiaohongshu internal UIDs follow the MongoDB ObjectID format:
      - First 4 bytes (8 hex chars): Unix timestamp in seconds
      - Remaining 8 bytes: machine ID, process ID, and random counter

    Args:
        uid: 24-character hexadecimal UID string.

    Returns:
        A timezone-aware datetime in UTC representing the account creation time.

    Raises:
        ValueError: If the UID is not a valid 24-character hex string.
    """
    if len(uid) != 24:
        raise ValueError(f"UID must be 24 characters long, got {len(uid)}: {uid!r}")
    try:
        int(uid, 16)
    except ValueError:
        raise ValueError(f"UID must be a hexadecimal string, got: {uid!r}")

    timestamp_seconds = int(uid[:8], 16)
    return datetime.datetime.fromtimestamp(timestamp_seconds, tz=datetime.timezone.utc)


# ---------------------------------------------------------------------------
# Xiaohongshu API helpers
# ---------------------------------------------------------------------------

_BASE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://www.xiaohongshu.com/",
    "Origin": "https://www.xiaohongshu.com",
}


def _build_session(cookies: dict | None) -> requests.Session:
    session = requests.Session()
    session.headers.update(_BASE_HEADERS)
    if cookies:
        session.cookies.update(cookies)
    return session


def _search_users(red_id: str, session: requests.Session) -> list[dict]:
    """
    Search Xiaohongshu for users matching *red_id* and return the raw user list.

    Tries the official web search endpoint; returns an empty list on any error.
    """
    url = "https://edith.xiaohongshu.com/api/sns/web/v1/user/search"
    params = {"keyword": red_id, "page": 1, "page_size": 20}
    try:
        resp = session.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if data.get("success"):
            return data.get("data", {}).get("users", [])
        print(f"[警告] API 返回错误 / API error: {data.get('msg', 'unknown')}")
    except requests.exceptions.RequestException as exc:
        print(f"[错误] 网络请求失败 / Network request failed: {exc}")
    return []


def _find_user(red_id: str, users: list[dict]) -> dict | None:
    """Return the user entry whose red_id matches exactly, or the first result."""
    for user in users:
        if user.get("red_id") == red_id:
            return user
    return users[0] if users else None


# ---------------------------------------------------------------------------
# Main query function
# ---------------------------------------------------------------------------

def query_registration_time(red_id: str, cookies: dict | None = None) -> None:
    """
    Look up the registration time for the Xiaohongshu user identified by *red_id*.

    Prints a human-readable summary to stdout.

    Args:
        red_id:  The user's 小红书号 (e.g. "123456789").
        cookies: Optional dict of Xiaohongshu session cookies.
    """
    print(f"正在查询小红书号 {red_id!r} 的注册时间…")
    print(f"Querying registration time for 小红书号: {red_id}")
    print()

    session = _build_session(cookies)
    users = _search_users(red_id, session)

    if not users:
        print("未找到用户，请检查网络连接或提供有效的 Cookie。")
        print("No users found. Check your network connection or provide valid cookies.")
        return

    user = _find_user(red_id, users)
    if user is None:
        print(f"未找到小红书号为 {red_id!r} 的用户。")
        print(f"No user found with 小红书号: {red_id}")
        return

    uid: str = user.get("userid") or user.get("uid") or ""

    print("用户信息 / User Info")
    print("-" * 40)
    print(f"  昵称   (Nickname):  {user.get('nickname', 'N/A')}")
    print(f"  小红书号 (RedId):   {user.get('red_id', 'N/A')}")
    print(f"  内部UID (UID):      {uid or 'N/A'}")

    if uid and len(uid) == 24:
        try:
            utc_time = decode_uid_timestamp(uid)
            beijing_time = utc_time.astimezone(datetime.timezone(datetime.timedelta(hours=8)))
            print(f"  注册时间 (Registration Time):")
            print(f"    UTC:      {utc_time.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            print(f"    北京时间: {beijing_time.strftime('%Y-%m-%d %H:%M:%S CST')}")
        except ValueError as exc:
            print(f"  [错误] 无法解析 UID 时间戳: {exc}")
    else:
        print(f"  [警告] 无法从 UID 解析注册时间（UID 格式不符合预期）。")
        print(f"  [Warning] Cannot decode registration time from UID (unexpected format).")


# ---------------------------------------------------------------------------
# Cookie loading helper
# ---------------------------------------------------------------------------

def load_cookies(path: str = "cookies.json") -> dict | None:
    """
    Load Xiaohongshu session cookies from a JSON file.

    The JSON file should be a flat key→value mapping, e.g.::

        {
            "web_session": "xxxx",
            "a1": "xxxx"
        }

    Returns the dict on success, or None if the file is missing or invalid.
    """
    try:
        with open(path, encoding="utf-8") as fh:
            cookies = json.load(fh)
        print(f"[信息] 已从 {path!r} 加载 Cookie。")
        print(f"[Info] Cookies loaded from {path!r}.")
        return cookies
    except FileNotFoundError:
        print(f"[警告] 未找到 Cookie 文件 {path!r}，将尝试无 Cookie 请求。")
        print(f"[Warning] Cookie file {path!r} not found; attempting unauthenticated request.")
        return None
    except json.JSONDecodeError as exc:
        print(f"[警告] Cookie 文件 {path!r} 格式有误: {exc}")
        print(f"[Warning] Invalid JSON in {path!r}: {exc}")
        return None


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="xhs_registration_time",
        description=(
            "查询小红书用户注册时间 / Query Xiaohongshu user registration time\n\n"
            "通过小红书号（RedId）查询用户的账号注册时间。\n"
            "Looks up a user's account registration time using their 小红书号 (RedId).\n\n"
            "认证说明 / Authentication:\n"
            "  将您的小红书登录 Cookie 保存为 cookies.json，脚本会自动加载。\n"
            "  Save your Xiaohongshu login cookies to cookies.json; the script loads it automatically."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "red_id",
        help="小红书号，例如 123456789 / 小红书号 (RedId), e.g. 123456789",
    )
    parser.add_argument(
        "--cookies",
        default="cookies.json",
        metavar="FILE",
        help="Cookie JSON 文件路径（默认: cookies.json）/ Path to cookie JSON file (default: cookies.json)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    cookies = load_cookies(args.cookies)
    print()
    query_registration_time(args.red_id, cookies)
    return 0


if __name__ == "__main__":
    sys.exit(main())
