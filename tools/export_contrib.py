"""Tải dữ liệu người dùng đã đồng ý góp (bảng contrib) về máy để huấn luyện lại mô hình.

Chỉ quản trị viên chạy, trên máy của mình, với khóa service_role (KHÔNG đưa khóa này lên app hay GitHub):

    SUPABASE_URL=... SUPABASE_SERVICE_KEY=... python tools/export_contrib.py out/

Kết quả:
    out/hw/<chữ>/<id>.png      ảnh viết tay 32x32 đã chuẩn hóa, xếp theo nhãn người dùng xác nhận
    out/hw_labels.csv          id, nhãn, dự đoán top-1 của mô hình lúc đó (để biết mô hình sai ở đâu)
    out/pron.jsonl             kết quả luyện phát âm
Sau đó chạy lại dli/handwriting_cnn.ipynb với dữ liệu gốc + out/hw để tinh chỉnh mô hình.
"""

import base64
import csv
import json
import os
import sys
import urllib.request
from pathlib import Path

URL = os.environ["SUPABASE_URL"].rstrip("/")
KEY = os.environ["SUPABASE_SERVICE_KEY"]
out = Path(sys.argv[1] if len(sys.argv) > 1 else "contrib_export")


def get(path: str):
    r = urllib.request.Request(URL + path, headers={"apikey": KEY, "Authorization": "Bearer " + KEY})
    with urllib.request.urlopen(r, timeout=60) as resp:
        return json.loads(resp.read())


rows, start = [], 0
while True:
    page = get(f"/rest/v1/contrib?select=id,kind,label,payload,created_at&order=id&offset={start}&limit=1000")
    rows += page
    if len(page) < 1000:
        break
    start += 1000

(out / "hw").mkdir(parents=True, exist_ok=True)
n_hw = n_pr = 0
with open(out / "hw_labels.csv", "w", newline="", encoding="utf-8") as f, open(out / "pron.jsonl", "w", encoding="utf-8") as fp:
    w = csv.writer(f)
    w.writerow(["id", "label", "model_top1"])
    for r in rows:
        if r["kind"] == "hw" and r["payload"].get("png"):
            d = out / "hw" / r["label"]
            d.mkdir(exist_ok=True)
            (d / f"{r['id']}.png").write_bytes(base64.b64decode(r["payload"]["png"]))
            w.writerow([r["id"], r["label"], r["payload"].get("top1", "")])
            n_hw += 1
        elif r["kind"] == "pron":
            fp.write(json.dumps({"target": r["label"], **r["payload"], "at": r["created_at"]}, ensure_ascii=False) + "\n")
            n_pr += 1
print(f"{n_hw} handwriting samples, {n_pr} pronunciation results -> {out}")
