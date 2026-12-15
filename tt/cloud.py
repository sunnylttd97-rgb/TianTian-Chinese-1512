"""Tài khoản và đồng bộ tiến độ qua Supabase.

Trình duyệt đăng nhập bằng supabase-js (Google hoặc liên kết qua email) rồi gửi access token
cho máy chủ. Máy chủ gọi REST của Supabase bằng chính token đó, nên Row Level Security bảo đảm
mỗi người chỉ đọc và ghi được dòng tiến độ của mình. Máy chủ không cần khóa service_role.

Khi chưa cấu hình SUPABASE_URL và SUPABASE_ANON_KEY, app chạy ở chế độ chỉ lưu trên trình duyệt.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import json
import os
import urllib.error
import urllib.request

URL = os.getenv("SUPABASE_URL", "").rstrip("/")
ANON = os.getenv("SUPABASE_ANON_KEY", "")
ENABLED = bool(URL and ANON)
VERSION = 1


class CloudError(Exception):
    def __init__(self, code: str, msg: str = ""):
        super().__init__(msg or code)
        self.code = code  # auth | net | server


def _req(method: str, path: str, token: str, body: object | None = None, prefer: str = "") -> object:
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(URL + path, data=data, method=method)
    r.add_header("apikey", ANON)
    r.add_header("Authorization", "Bearer " + token)
    r.add_header("Content-Type", "application/json")
    if prefer:
        r.add_header("Prefer", prefer)
    try:
        with urllib.request.urlopen(r, timeout=12) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        raise CloudError("auth" if e.code in (401, 403) else "server", f"{e.code}") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise CloudError("net", str(e)) from e


async def user(token: str) -> dict:
    """Kiểm tra token, trả về {id, email, name, avatar}."""
    u = await asyncio.to_thread(_req, "GET", "/auth/v1/user", token)
    if not isinstance(u, dict) or not u.get("id"):
        raise CloudError("auth")
    meta = u.get("user_metadata") or {}
    return {"id": u["id"], "email": u.get("email") or "", "name": meta.get("full_name") or meta.get("name") or "", "avatar": meta.get("avatar_url") or ""}


async def pull(token: str, uid: str) -> dict | None:
    rows = await asyncio.to_thread(_req, "GET", f"/rest/v1/progress?select=data,updated_at&user_id=eq.{uid}", token)
    if isinstance(rows, list) and rows:
        d = rows[0].get("data")
        return d if isinstance(d, dict) else None
    return None


async def push(token: str, uid: str, data: dict) -> None:
    body = {"user_id": uid, "data": data, "updated_at": dt.datetime.now(dt.timezone.utc).isoformat()}
    await asyncio.to_thread(_req, "POST", "/rest/v1/progress?on_conflict=user_id", token, body, "resolution=merge-duplicates,return=minimal")


async def delete_me(token: str) -> None:
    """Xóa tài khoản và toàn bộ dữ liệu (hàm SQL delete_me, xem supabase/tiantian_py.sql)."""
    await asyncio.to_thread(_req, "POST", "/rest/v1/rpc/delete_me", token, {})


# ---------------- gộp tiến độ hai nơi ----------------
def pack(done_raw: str, ch_raw: str, place_raw: str, cur_lv: str) -> dict:
    def js(s, d):
        try:
            v = json.loads(s or "")
            return v if isinstance(v, type(d)) else d
        except Exception:  # noqa: BLE001
            return d

    return {"v": VERSION, "done": sorted(set(js(done_raw, []))), "ch": js(ch_raw, {}), "place": js(place_raw, {}) if place_raw else {}, "lv": cur_lv or "0"}


def _merge_ch(a: dict, b: dict) -> dict:
    if not a:
        return dict(b or {})
    if not b:
        return dict(a)
    out = dict(b)
    out.update({k: v for k, v in a.items() if k not in ("W", "days", "passed", "streak", "best", "last")})
    # từng từ: giữ bản đã học kỹ hơn (hộp cao hơn), bằng nhau thì lấy hạn ôn muộn hơn
    W = dict(b.get("W") or {})
    for k, r in (a.get("W") or {}).items():
        o = W.get(k)
        if not o or (r[0], r[1]) > (o[0], o[1]):
            W[k] = r
    out["W"] = W
    days = dict(b.get("days") or {})
    for k, d in (a.get("days") or {}).items():
        o = days.get(k)
        days[k] = d if not o or d.get("tot", 0) >= o.get("tot", 0) else o
    out["days"] = days
    out["passed"] = {**(b.get("passed") or {}), **(a.get("passed") or {})}
    la, lb = a.get("last") or "", b.get("last") or ""
    src = a if la >= lb else b
    out["last"], out["streak"] = src.get("last"), src.get("streak", 0)
    out["best"] = max(a.get("best", 0), b.get("best", 0))
    return out


def merge(local: dict, remote: dict | None) -> dict:
    """Gộp tiến độ trên máy với bản trên máy chủ, không làm mất bài nào đã học."""
    if not remote:
        return local
    return {
        "v": VERSION,
        "done": sorted(set(local.get("done", [])) | set(remote.get("done", []))),
        "ch": _merge_ch(local.get("ch") or {}, remote.get("ch") or {}),
        "place": local.get("place") or remote.get("place") or {},
        "lv": local.get("lv") if local.get("lv") not in (None, "", "0") else remote.get("lv", "0"),
    }


async def contribute(token: str, uid: str, kind: str, label: str, payload: dict) -> None:
    """Lưu một mẫu dữ liệu người dùng đã đồng ý góp (bảng contrib) để huấn luyện lại mô hình."""
    body = {"user_id": uid, "kind": kind, "label": label[:40], "payload": payload}
    await asyncio.to_thread(_req, "POST", "/rest/v1/contrib", token, body, "return=minimal")
