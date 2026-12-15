"""Chép nguyên văn đề mẫu Band B đề 1 (nghe + đọc) và Band C đề 1 (đọc) thành tt/data/official/B1.json, C1.json.

Chữ lấy thẳng từ PDF đề (pdftotext -layout), phần chỉ có ở dạng ảnh (thông báo, bảng biểu) được gõ lại.
Đáp án: phần nghe B1 và toàn bộ phần đọc không có đáp án chính thức đi kèm, nên được giải tay và ghi ở ANS bên dưới.

    python tools/build_bc.py /đường/dẫn/thư/mục/exam
(thư mục có pdf/read_b_1.pdf, pdf/listen_b_1.pdf, pdf/read_c_1.pdf, keys/B/đáp án đề 1.pdf)
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "tt" / "data" / "official"
L = "ABCD"


def pdftext(p: Path) -> str:
    return subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True, check=True).stdout.replace("\f", "\n")


def join(lines: list[str]) -> str:
    """Nối các dòng bị ngắt trong PDF; giữ ngắt đoạn ở dòng bắt đầu bằng hai khoảng trắng."""
    paras, cur = [], ""
    for ln in lines:
        if not ln.strip():
            continue
        if re.match(r"^\s{2,}\S", ln) and cur and re.match(r"^ {2}\S", ln):
            paras.append(cur)
            cur = ""
        cur += re.sub(r"\s+", "", ln) if re.search(r"[一-鿿]", ln) else ln.strip()
    if cur:
        paras.append(cur)
    return "\n".join(paras)


OPT2 = re.compile(r"（([A-D])）\s*(\S+)\s+（([A-D])）\s*(\S+)")
OPT1 = re.compile(r"^\s*[（(]\s*([A-D])\s*[）)]\s*(.+?)\s*$")


def cloze_groups(txt: str, upto: str) -> list[dict]:
    body = txt[: txt.index(upto)]
    blocks = re.split(r"\n（[一二三四五六七八九十]+）\n", body)[1:]
    groups = []
    for b in blocks:
        lines = b.split("\n")
        k = next(i for i, ln in enumerate(lines) if re.match(r"^\s*\d+\.\s+\d+\.\s*$", ln))
        passage = join(lines[:k])
        opts: dict[int, list[str]] = {}
        cur = None
        for ln in lines[k:]:
            m = re.match(r"^\s*(\d+)\.\s+(\d+)\.\s*$", ln)
            if m:
                cur = (int(m.group(1)), int(m.group(2)))
                opts.setdefault(cur[0], [])
                opts.setdefault(cur[1], [])
                continue
            m = OPT2.search(ln)
            if m and cur:
                opts[cur[0]].append(m.group(2))
                opts[cur[1]].append(m.group(4))
        nums = sorted(opts)
        for n in nums:
            passage = re.sub(rf"(?<![\d/])\s*{n}\s+(?=\S)", f"({n})", passage, count=1) if f"({n})" not in passage else passage
        # chỗ trống kiểu "既…又…" xuất hiện hai lần cùng số
        for n in nums:
            passage = re.sub(rf"(?<=[一-鿿，。、；：「」])\s*{n}(?=[一-鿿，。、；：「」？！])", f"({n})", passage)
        missing = [n for n in nums if f"({n})" not in passage]
        assert not missing, (missing, passage[:200])
        groups.append({"nums": nums, "text": passage, "opts": opts})
    return groups


def read_groups(txt: str, start: str) -> list[dict]:
    body = txt[txt.index(start):]
    body = body[body.index("（第 7 題省略）"):]
    blocks = re.split(r"\n（[一二三四五六七八九十]+）\n", body)[1:]
    out = []
    for b in blocks:
        lines = b.split("\n")
        qi = [i for i, ln in enumerate(lines) if re.match(r"^\s*\d{2}\.\s", ln)]
        passage = join(lines[: qi[0]]) if qi else ""
        qs = []
        for j, i in enumerate(qi):
            end = qi[j + 1] if j + 1 < len(qi) else len(lines)
            m = re.match(r"^\s*(\d{2})\.\s*(.+)$", lines[i])
            q, o = m.group(2).strip(), []
            for ln in lines[i + 1 : end]:
                mo = OPT1.match(ln)
                if mo:
                    o.append(mo.group(2))
                elif ln.strip() and not o:
                    q += ln.strip()
            qs.append({"n": int(m.group(1)), "q": re.sub(r"\s+", "", q), "o": o[:4]})
        out.append({"text": passage, "qs": qs})
    return out


# ---------------- phần chỉ có ở dạng ảnh: gõ lại ----------------
B_NOTICES = {
    21: "【水果不包裝，生活更環保！】\n為減少海洋塑膠汙染，美美超市的水果將不再提供袋子、盒子。\n你想買多少，就拿多少！！\n我們使用特殊技術維持水果新鮮，讓您買到最新鮮的水果！\n購買須知：\n1. 請先把水果放在我們的籃子裡，再拿給店員。\n2. 店員會先把您的水果分不同的種類，量一量它們的重量，機器會再把金額印在價錢貼紙上。\n3. 店員會把那張價錢貼紙貼在您的水果上，您再拿去櫃檯付錢。\n※請注意，沒有價錢貼紙不能算錢※\n～謝謝您的合作，美美超級市場感謝您～",
    23: "作者：孫小美\n標題：[徵人] 八月中 計程車 西西蘋果園\n時間：2018年7月9日 星期一 21:34:44\n\n我和我的朋友兩個人預計 8/15 左右去西西蘋果園玩，我們打算從西西火車站搭計程車來回，大約兩千元。\n想徵求兩到三個女生跟我們一起坐車，這樣平均一人就只要四百或五百元！\n有興趣的話請寫信到這個信箱：xiaomei123@cmail.com\n※ 年齡不限。不過，如果跟我們一樣是大學生更好，這樣在車上應該比較有話題聊！\n※ 日期可以稍微調整，前後一個禮拜我們都方便，歡迎來信討論。",
    25: "【研究新發現　腦力回復不是夢！】\n常覺得越老，腦筋越不靈活嗎？想靠維他命或反覆做同件事來加強記憶力嗎？但最新研究顯示，保養產品無法對腦部老化發揮作用，一直做同樣的事情，也將限制腦部發展。\n本公司針對長輩設計了刺激大腦活動課程。內容包括腦神經理論、團體活動、刺激的電腦遊戲。透過學習新知識、參與社交活動、玩電子遊戲，有效增進大腦活力！\n即日起歡迎年滿六十五歲、認得字、無心臟疾病且具行動能力的長者報名參加。\n◇詳細資訊請見官網：http://www.brain123.com",
    31: "【亞洲各國社會住宅比較】\n國家｜韓國｜新加坡｜台灣\n名稱｜公共住宅、國民賃貸住宅｜出租組屋｜社會住宅\n戶數佔住宅存量｜9.6%｜8.7%｜0.08%\n推動主體｜政府公法人｜建屋發展局｜地方政府\n月租金｜依家庭收入｜依家庭收入、申請組屋次數及房型，約624～6600元｜早期數百至數千元，近期1-2萬元\n租期｜部分無限制，部分30-50年｜無｜早期無限制，近年限定約5年\n資料來源：社會住宅推動聯盟",
    38: "【租車費用】\n● 平日租車，可享有六折優惠；假日連續租車兩天以上，第二天享有九折優惠，第三天以上八五折。\n● 每日不得開車超過四百公里，每超出一公里加收二元。\n● 超過約定時間還車一小時以上者，每小時加收每日租金十分之一，超過六小時以上，以一日租金計算。\n＊平日為週一至週四；假日為週五至週日、國定假日及前一日。\n【注意事項】\n1. 租車者須滿二十歲，取車時需檢查身分證(或護照)和汽車駕駛證明。\n2. 本公司僅限信用卡付費，不收手續費。\n3. 請在以下營業時間辦理取車或還車服務：\n　■ 一般門市：上午八點至晚上七點\n　■ 機場及車站櫃台：上午七點至晚上九點\n4. 本公司網站不接受出發日前三天訂車，欲在三天內租車者請直接詢問門市。可提前一個月至本公司網站訂車，但需先刷卡付清所有費用。如果取消訂車，費用退還規定如下：\n　■ 預定取車日取消或未通知取消，不退還費用。\n　■ 預定取車日前取消，退還總金額80%。",
}
C_MANUAL = (
    "【定期保養和簡易維修】\n引擎機油\n在每次騎乘機車前，應檢查引擎機油量以及機油是否洩漏。若發現任何漏油跡象，請回本廠檢查。當機油更換指示器亮燈閃爍時，應更換引擎機油和清潔機油濾網。\n"
    "檢查引擎機油量\n1. 請使用主支架駐車。傾斜的車身會導致誤判。\n2. 啟動引擎，怠速運轉暖車 2～3 分鐘後熄火。\n3. 等待 2、3 分鐘讓機油沉澱，接著逆時針方向旋轉取出機油加油蓋，將加油蓋上的油尺擦拭乾淨，再插回機油加油口（不可旋入）。將加油蓋取出，再次檢查量油尺上的機油量。\n"
    "4. 若引擎機油低於下限，則添加建議使用的機油至正確的高度。\n5. 檢查機油加油蓋的護油圈是否完好，必要時更換新品。\n6. 檢查完畢，將量油尺插回機油加油口，然後順時針方向旋轉鎖緊機油加油蓋。\n"
    "註：騎乘中的機車引擎已充分暖車，即不需再暖車。引擎機油量應介於上限與下限之間。"
)

# ---------------- đáp án (giải tay) ----------------
B_READ = "ADCBDD" "BBCDCA" "CBDDAC" "CC" "DC" "AB" "AB" "AD" "CA" "DB" "DA" "ADA" "CBA" "BAC" "CBD" "BCBD"
B_LISTEN = "ACDCABCCDD" "ABDDADBCDC" "BCDCAABABA" "BABCCBDCAB" "CADCDBABDA"
C_READ = "BDCABD" "DBABBA" "ADBADC" "AB" "DC" "BAC" "CACD" "AACD" "CABDB" "DADCAB" "CBCDCB"


def build_b(exam: Path) -> dict:
    rtxt = pdftext(exam / "pdf" / "read_b_1.pdf")
    cg = cloze_groups(rtxt, "二、閱讀理解")
    rg = read_groups(rtxt, "二、閱讀理解")
    reading = []
    for g in cg:
        reading.append({"text": g["text"], "qs": [{"o": g["opts"][n], "a": L.index(B_READ[n - 1]), "n": n} for n in g["nums"]]})
    readcomp = []
    for g in rg:
        first = g["qs"][0]["n"]
        text = B_NOTICES.get(first) or g["text"]
        readcomp.append({"text": text, "qs": [{"q": q["q"], "o": q["o"], "a": L.index(B_READ[q["n"] - 1])} for q in g["qs"]]})
    stxt = pdftext(exam / "keys" / "B" / "đáp án đề 1.pdf")
    otxt = pdftext(exam / "pdf" / "listen_b_1.pdf")
    opts = parse_listen_opts(otxt)
    single, groups = parse_script(stxt)
    for it in single:
        it["o"], it["a"] = opts[it["n"]], L.index(B_LISTEN[it["n"] - 1])
    for g in groups:
        for q in g["qs"]:
            q["o"], q["a"] = opts[q["n"]], L.index(B_LISTEN[q["n"] - 1])
    part1_groups = [g for g in groups if g["qs"][0]["n"] <= 30]
    part2_groups = [g for g in groups if g["qs"][0]["n"] > 30]
    instr_dlg = {
        "zh": "在這個部分，每題你會聽到一段對話和一個問題，請從(A)(B)(C)(D)中選出正確的答案。有些對話後面有兩到三個問題。",
        "vi": "Mỗi câu bạn nghe một đoạn hội thoại và câu hỏi, rồi chọn đáp án đúng trong (A)(B)(C)(D). Có đoạn hội thoại đi kèm hai đến ba câu hỏi.",
        "en": "For each item you hear a dialogue and a question; choose (A)(B)(C) or (D). Some dialogues have two or three questions.",
    }
    instr_mono = {
        "zh": "在這個部分，你會聽到一段話，然後回答兩到三個問題，請從(A)(B)(C)(D)中選出正確的答案。",
        "vi": "Bạn nghe một đoạn văn nói rồi trả lời hai đến ba câu hỏi, chọn đáp án đúng trong (A)(B)(C)(D).",
        "en": "You hear a passage and answer two or three questions; choose (A)(B)(C) or (D).",
    }
    return {
        "id": "OFF-B1", "band": "B", "official": True,
        "title": {"zh": "華語文能力測驗 進階高階級 模擬試題 第一回", "vi": "Band B · Đề mẫu số 1 (nguyên văn)", "en": "Band B · Official sample test 1"},
        "listening": {"time": 60, "parts": [
            {"zh": "第一部分 對話", "vi": "Phần 1 · Hội thoại", "en": "Part 1 · Dialogues", "instr": instr_dlg, "type": "dlgtxt", "from": 1, "to": 13, "repeat": 1,
             "items": [{"script": it["d"], "q": it["q"], "o": it["o"], "a": it["a"]} for it in single]},
            {"zh": "第一部分 對話（題組）", "vi": "Phần 1 · Hội thoại (nhóm câu)", "en": "Part 1 · Dialogues (sets)", "instr": instr_dlg, "type": "grp", "from": 14, "to": 30, "repeat": 1,
             "groups": [{"intro": g["intro"], "d": g["d"], "qs": [{"q": q["q"], "o": q["o"], "a": q["a"]} for q in g["qs"]]} for g in part1_groups]},
            {"zh": "第二部分 段落", "vi": "Phần 2 · Đoạn văn", "en": "Part 2 · Monologues", "instr": instr_mono, "type": "grp", "from": 31, "to": 50, "repeat": 1,
             "groups": [{"intro": g["intro"], "mono": g["mono"], "qs": [{"q": q["q"], "o": q["o"], "a": q["a"]} for q in g["qs"]]} for g in part2_groups]},
        ]},
        "reading": {"time": 60, "parts": [
            {"zh": "一、選詞填空", "vi": "Phần 1 · Chọn từ điền vào chỗ trống", "en": "Part 1 · Cloze",
             "instr": {"zh": "每一段短文有幾個空格，每個空格有四個選項，請選出正確的答案完成短文。", "vi": "Mỗi đoạn văn có vài chỗ trống, mỗi chỗ có bốn phương án. Hãy chọn đáp án đúng để hoàn thành đoạn văn.", "en": "Each passage has several gaps with four options each. Choose the right answer to complete it."},
             "type": "gapset", "from": 1, "to": 18, "groups": [{"text": g["text"], "qs": [{"o": q["o"], "a": q["a"]} for q in g["qs"]]} for g in reading]},
            {"zh": "二、閱讀理解", "vi": "Phần 2 · Đọc hiểu", "en": "Part 2 · Reading comprehension",
             "instr": {"zh": "請閱讀材料或短文，並根據內容回答幾個問題。", "vi": "Đọc tài liệu hoặc đoạn văn rồi trả lời câu hỏi theo nội dung.", "en": "Read the material or passage and answer the questions."},
             "type": "read", "from": 19, "to": 50, "groups": readcomp},
        ]},
    }


def build_c(exam: Path) -> dict:
    rtxt = pdftext(exam / "pdf" / "read_c_1.pdf")
    cg = cloze_groups(rtxt, "二、閱讀理解")
    rg = read_groups(rtxt, "二、閱讀理解")
    reading = [{"text": g["text"], "qs": [{"o": g["opts"][n], "a": L.index(C_READ[n - 1])} for n in g["nums"]]} for g in cg]
    readcomp = []
    for g in rg:
        first = g["qs"][0]["n"]
        text = C_MANUAL if first == 23 else g["text"]
        qs = []
        for q in g["qs"]:
            o = q["o"]
            if q["n"] == 43 and len(o) == 4 and o[3] == "她與對方勢均力敵":
                pass
            qs.append({"q": q["q"], "o": o, "a": L.index(C_READ[q["n"] - 1])})
        readcomp.append({"text": text, "qs": qs})
    return {
        "id": "OFF-C1", "band": "C", "official": True,
        "title": {"zh": "華語文能力測驗 流利精通級 模擬試題 第一回（閱讀）", "vi": "Band C · Đề mẫu số 1 · Đọc (nguyên văn)", "en": "Band C · Official sample test 1 · Reading"},
        "reading": {"time": 60, "parts": [
            {"zh": "一、選詞填空", "vi": "Phần 1 · Chọn từ điền vào chỗ trống", "en": "Part 1 · Cloze",
             "instr": {"zh": "每一段短文有幾個空格，每個空格有四個選項，請選出正確的答案完成短文。", "vi": "Mỗi đoạn văn có vài chỗ trống, mỗi chỗ có bốn phương án. Hãy chọn đáp án đúng để hoàn thành đoạn văn.", "en": "Each passage has several gaps with four options each. Choose the right answer to complete it."},
             "type": "gapset", "from": 1, "to": 18, "groups": reading},
            {"zh": "二、閱讀理解", "vi": "Phần 2 · Đọc hiểu", "en": "Part 2 · Reading comprehension",
             "instr": {"zh": "請閱讀短文，並根據內容回答幾個問題。", "vi": "Đọc đoạn văn rồi trả lời câu hỏi theo nội dung.", "en": "Read the passage and answer the questions."},
             "type": "read", "from": 19, "to": 50, "groups": readcomp},
        ]},
    }


def parse_listen_opts(txt: str) -> dict[int, list[str]]:
    out: dict[int, list[str]] = {}
    cur = None
    for ln in txt.split("\n"):
        m = re.match(r"^\s*(\d{1,2})\.\s*$", ln)
        if m:
            cur = int(m.group(1))
            out[cur] = []
            continue
        mo = OPT1.match(ln)
        if mo and cur:
            out[cur].append(mo.group(2).strip())
    return out


def _lines(block: str) -> list[list[str]]:
    d = []
    for ln in block.split("\n"):
        m = re.match(r"^\s*([男女])\s*：\s*(.*)$", ln)
        if m:
            d.append([m.group(1), m.group(2).strip()])
        elif ln.strip() and d and not re.match(r"^\s*\d{2}\.", ln):
            d[-1][1] += ln.strip()
    for x in d:
        x[1] = re.sub(r"\s+", "", x[1])
    return d


def parse_script(txt: str):
    txt = unicodedata.normalize("NFC", txt)
    p1, p2 = txt.split("第二部分")
    single, groups = [], []
    # câu đơn 1-13
    for m in re.finditer(r"\n(\d{1,2})\.\n(.*?)(?=\n\d{1,2}\.\n|\n請聽)", p1, re.S):
        n = int(m.group(1))
        if n > 13:
            continue
        d = _lines(m.group(2))
        single.append({"n": n, "d": d[:-1], "q": d[-1][1]})
    # nhóm câu trong phần 1 và phần 2
    for part, mono in ((p1, False), (p2, True)):
        for m in re.finditer(r"((?:請聽|下面是|在荷蘭)[^\n]*(?:\n[^\n]*?)??(?:問題[。：:]))(.*?)(?=\n(?:請聽|下面是|在荷蘭)|\Z)", part, re.S):
            intro = re.sub(r"\s+", "", m.group(1))
            body = m.group(2)
            qs = [{"n": int(a), "q": b.strip()} for a, b in re.findall(r"\n\s*(\d{2})\.\s*(\S[^\n]*)", body)]
            if not qs:
                continue
            body_wo_q = re.split(r"\n\s*\d{2}\.\s", body)[0]
            body_wo_q = body_wo_q.split("現在請聽")[-1]
            body_wo_q = re.sub(r"^[^\n]*\n", "", body_wo_q, count=1) if "現在請聽" in body else body_wo_q
            if mono:
                text = join([ln for ln in body_wo_q.split("\n") if not re.match(r"^\s*Ⅰ|^\s*Ⅱ|^\s*Ⅲ", ln)])
                groups.append({"intro": intro, "mono": text.replace("\n", ""), "d": [], "qs": qs})
            else:
                groups.append({"intro": intro, "d": _lines(body_wo_q), "mono": "", "qs": qs})
    return single, groups


def check(t: dict) -> None:
    nums = []
    for sk in ("listening", "reading"):
        if sk not in t:
            continue
        n = 0
        for p in t[sk]["parts"]:
            items = p.get("items") or [q for g in p["groups"] for q in g["qs"]]
            for q in items:
                n += 1
                assert len(q["o"]) == 4, (t["id"], sk, n, q)
                assert 0 <= q["a"] < 4
            assert n == p["to"], (t["id"], sk, p["to"], n)
        nums.append((sk, n))
    print(t["id"], nums)


if __name__ == "__main__":
    exam = Path(sys.argv[1] if len(sys.argv) > 1 else "/home/claude/exam")
    assert len(B_READ) == 50 and len(B_LISTEN) == 50 and len(C_READ) == 50, (len(B_READ), len(B_LISTEN), len(C_READ))
    for name, t in (("B1", build_b(exam)), ("C1", build_c(exam))):
        check(t)
        (OUT / f"{name}.json").write_text(json.dumps(t, ensure_ascii=False, indent=1), "utf-8")
