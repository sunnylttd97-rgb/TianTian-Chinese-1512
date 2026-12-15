"""Kiểm tra dữ liệu và logic cốt lõi: chạy `pytest -q` trong thư mục dự án."""

import json
import re
from pathlib import Path

import pytest

from tt import cloud, data
from tt.i18n import LANGS, T

D = Path(__file__).resolve().parent.parent / "tt" / "data"


# ---------- giao diện nhiều ngôn ngữ ----------
def test_every_language_has_every_key():
    for code, _ in LANGS:
        assert set(T[code]) == set(T["en"]), code


@pytest.mark.parametrize("code", [c for c, _ in LANGS])
def test_placeholders_match_english(code):
    for k, v in T[code].items():
        assert set(re.findall(r"\{\w+\}", v)) == set(re.findall(r"\{\w+\}", T["en"][k])), (code, k)


# ---------- đề thi ----------
def _questions(paper):
    for sk in ("listening", "reading"):
        for p in (paper.get(sk) or {}).get("parts", []):
            if "items" in p:
                yield from ((sk, p, q) for q in p["items"])
            elif "groups" in p:
                yield from ((sk, p, q) for g in p["groups"] for q in g["qs"])
            elif p["type"] == "para":
                for a in p["answers"]:
                    yield sk, p, {"o": p["opts"], "a": a}


@pytest.mark.parametrize("f", sorted((D / "official").glob("*.json")) + [D / "exam_a1.json"], ids=lambda p: p.name)
def test_exam_answers_valid_and_numbered(f):
    paper = json.loads(f.read_text("utf-8"))
    for sk, p, q in _questions(paper):
        assert 0 <= q["a"] < len(q["o"]), (f.name, sk, p["from"], q)
    for sk in ("listening", "reading"):
        if sk in paper:
            n = sum(1 for s, _, _ in _questions(paper) if s == sk)
            assert n == paper[sk]["parts"][-1]["to"], (f.name, sk, n)


# ---------- bài học ----------
def test_lessons_have_vietnamese_meanings():
    missing = [i for x in data.LESSONS for i in x["words"] if i in data.BY_ID and not data.BY_ID[i][5]]
    assert not missing


def test_lesson_quiz_answers_in_range():
    for x in data.LESSONS:
        for q in x.get("quiz") or []:
            assert 0 <= q["a"] < len(q["opts"]), x["id"]


def test_vietnamese_distractors_stay_vietnamese():
    w = data.BY_ID[data.pool(3)[0]]
    for _ in range(20):
        for o in data.distract(w, 3, 3, lambda o: data.mean(o, "vi"), "vi"):
            assert o[5]


# ---------- chấm phát âm ----------
def test_pron_exact_and_homophone():
    assert data.pron_score("老師", "老師")["score"] == 100
    assert data.pron_score("老師", "老师")["score"] == 100  # máy trả về giản thể
    assert data.pron_score("我叫王大明", "我叫王大名")["score"] == 100  # đồng âm cùng thanh


def test_pron_tone_error_is_half():
    r = data.pron_score("老師", "老是")
    assert [x["st"] for x in r["items"]] == ["ok", "tone"] and r["score"] == 75
    assert "thanh 4" in data.pron_notes(r["items"], "vi")


def test_pron_missing_chars():
    assert data.pron_score("你好", "")["score"] == 0


def test_split_pinyin():
    assert data.split_py("lǎoshī") == ["lǎo", "shī"]
    assert data.split_py("xuéxiào") == ["xué", "xiào"]


# ---------- đồng bộ tài khoản ----------
def test_merge_keeps_both_sides():
    local = {"v": 1, "done": ["0-03"], "ch": {"lv": 0, "W": {"7": [1, 5, 1], "9": [1, 5, 0]}, "days": {"d2": {"tot": 10}}, "last": "2026-12-14", "streak": 1, "best": 2}, "place": {}, "lv": "0"}
    remote = {"v": 1, "done": ["0-01"], "ch": {"lv": 0, "W": {"7": [3, 99, 0]}, "days": {"d1": {"tot": 20}}, "last": "2026-12-10", "streak": 3, "best": 5}, "place": {}, "lv": "2"}
    m = cloud.merge(local, remote)
    assert m["done"] == ["0-01", "0-03"]
    assert m["ch"]["W"]["7"] == [3, 99, 0] and "9" in m["ch"]["W"]
    assert set(m["ch"]["days"]) == {"d1", "d2"}
    assert m["ch"]["streak"] == 1 and m["ch"]["best"] == 5
    assert m["lv"] == "2"


def test_merge_without_remote_is_identity():
    local = cloud.pack('["0-01"]', "{}", "", "0")
    assert cloud.merge(local, None) == local


# ---------- mô hình CNN nhận dạng chữ viết tay ----------
def test_handwriting_model_recognises_dataset_style_input():
    import numpy as np
    from PIL import Image, ImageDraw

    from tt import hwr

    assert hwr.MODEL is not None and len(hwr.MODEL.labels) == 1403
    img = Image.new("L", (300, 300), 255)
    d = ImageDraw.Draw(img)
    for a, b in (((60, 110), (240, 110)), ((150, 40), (150, 120)), ((150, 120), (70, 250)), ((155, 125), (245, 250))):
        d.line([a, b], fill=0, width=12)
    top = [c for c, _ in hwr.MODEL.predict_image(img, 5)]
    assert "大" in top
    a = hwr.normalize(img)
    assert a.shape == (32, 32) and 0 <= a.min() and a.max() <= 1
    assert len(hwr.to_png_b64(a)) < 2000
