"""Điền nghĩa tiếng Việt (cột 5) và bản dịch câu ví dụ (cột 9) còn thiếu trong words.json.
Chạy: python tools/apply_vi.py   (chỉ điền vào ô đang trống)"""
import json, pathlib
R = pathlib.Path(__file__).resolve().parent.parent
P = R / "tt/data/words.json"
W = json.loads(P.read_text(encoding="utf-8"))
by = {w[0]: w for w in W}
def load(name):
    out = {}
    for ln in (R / "tools" / name).read_text(encoding="utf-8").splitlines():
        if "|" in ln:
            i, v = ln.split("|", 1); out[int(i)] = v.strip()
    return out
n = m = 0
for i, v in load("vi_meanings.txt").items():
    if i in by and not by[i][5]: by[i][5] = v; n += 1
for i, v in load("vi_examples.txt").items():
    if i in by and by[i][7] and not by[i][9]: by[i][9] = v; m += 1
P.write_text(json.dumps(W, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("meanings", n, "examples", m)
