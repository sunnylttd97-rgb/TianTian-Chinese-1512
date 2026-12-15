"""Trang chủ (danh sách bài), trang bài học, từ điển."""

from __future__ import annotations

import re

import reflex as rx

from .state import Dict, Home, Lesson, S
from .ui import busy, err_text, ph, say_js, seal, shell, spk



# ---------------- trang chủ ----------------
def word_of_day() -> rx.Component:
    """Thẻ "Chữ của ngày": như trang 生字簿 của học sinh Đài Loan, chữ trong ô 田字格, bên cạnh là cột chú âm."""
    w = Home.word_day
    return rx.el.div(
        rx.el.span(S.t["word_day"], class_name="wd-tag"),
        rx.el.div(
            rx.el.div(rx.el.span(w["f"], class_name="wd-char"), class_name="wd-grid"),
            rx.cond(w["zy"] != "", rx.el.div(w["zy"], class_name="wd-zy", aria_label="注音")),
            class_name="wd-sheet",
        ),
        rx.el.div(w["py"], class_name="wd-py"),
        rx.el.div(w["m"], class_name="wd-m"),
        rx.cond(w["hv"] != "", rx.el.div(S.t["hanviet"] + " · " + w["hv"], class_name="wd-hv")),
        rx.el.div(spk(w["f"]), class_name="mt-2"),
        class_name="wd-card",
    )


def level_btn(t: dict) -> rx.Component:
    on = Home.cur_lv == t["i"]
    return rx.el.button(
        rx.el.span(t["seal"], class_name="seal-o", style={"color": t["c"], "border_color": t["c"]}),
        rx.el.div(rx.el.b(t["cefr"]), rx.el.span(t["zh"], class_name="zh")),
        class_name=rx.cond(on, "lvbtn on", "lvbtn"),
        style={"--lc": t["c"]},
        on_click=Home.pick_level(t["i"]),
        type="button",
    )


def lesson_card(x: dict) -> rx.Component:
    return rx.el.a(
        rx.el.div(ph(x["icon"]), class_name="art"),
        rx.el.div(
            rx.el.div(x["no"], class_name="no"),
            rx.el.div(x["zh"], class_name="zt"),
            rx.el.div(x["tr"], class_name="vt"),
            class_name="bd",
        ),
        rx.cond(x["done"] == "1", rx.el.span("完", class_name="seal stamp")),
        href="/lesson/" + x["id"],
        class_name="lcard",
        style={"--lc": x["c"], "--lt": x["lt"]},
    )


def home() -> rx.Component:
    n = Home.next_lesson
    i = Home.lv_info
    return shell(
        rx.el.section(
            rx.el.div(
                rx.el.div(Home.date_zh, class_name="eyebrow-date"),
                rx.el.div(rx.el.img(src="/bear.svg", alt="", class_name="bear-hi"), rx.el.h1(S.t["hello"], class_name="h1"), class_name="row", style={"flex_wrap": "nowrap", "gap": "14px"}),
                rx.el.p(S.t["hero_lead"], class_name="lead"),
                rx.el.a(
                    rx.el.span(ph(n["icon"], 28), style={"width": "52px", "height": "52px", "border_radius": "14px", "background": "var(--zhu-tint)", "color": "var(--zhu)", "display": "grid", "place_items": "center", "flex": "none"}),
                    rx.el.div(
                        rx.el.div(rx.cond(n["first"] == "1", S.t["start_first"], S.t["continue"]), class_name="muted"),
                        rx.el.div(n["zh"], class_name="zh", style={"font_size": "22px", "font_weight": "700"}),
                        rx.el.div(n["tr"], style={"font_size": "14px", "color": "var(--ink-2)"}),
                        style={"flex": "1"},
                    ),
                    ph("arrow-right", 22),
                    href="/lesson/" + n["id"],
                    class_name="continue",
                ),
                class_name="hero-l",
            ),
            word_of_day(),
            class_name="hero",
        ),
        rx.el.div(rx.el.span("級", class_name="zh"), rx.el.span(S.t["levels"], class_name="muted"), class_name="sec-h"),
        rx.el.div(rx.foreach(Home.level_tabs, level_btn), class_name="levels"),
        rx.el.div(
            rx.el.span(i["seal"], class_name="seal", style={"background": i["c"]}),
            rx.el.div(
                rx.el.div(rx.el.span(i["zh"], class_name="zh", style={"font_size": "24px", "font_weight": "700"}), rx.el.span("  " + i["cefr"], class_name="muted"), ),
                rx.el.div(i["name"], style={"font_weight": "500"}),
                style={"flex": "1", "min_width": "180px"},
            ),
            rx.el.div(rx.el.b(i["words"], style={"font_size": "22px"}), rx.el.div(S.t["level_words"], class_name="muted")),
            rx.el.div(rx.el.b(i["done"], style={"font_size": "22px"}), rx.el.div(S.t["done_n"], class_name="muted")),
            class_name="lvinfo",
            style={"--lc": i["c"], "--lt": i["lt"]},
        ),
        rx.el.div(rx.foreach(Home.lesson_cards, lesson_card), class_name="lesson-grid"),
    )


# ---------------- bài học ----------------
TABS = [("vocab", "t_vocab", "cards"), ("dialog", "t_dialog", "chats-circle"), ("read", "t_read", "book-open-text"), ("gram", "t_gram", "tree-structure"), ("quiz", "t_quiz", "check-square-offset")]


def pron_row(w: dict, k: str) -> rx.Component:
    """Hàng ghi âm cho từ (k="w") hoặc câu ví dụ (k="s"): nút nói, nghe lại giọng mình, điểm và lời nhận xét."""
    key = w["k" + k]
    return rx.el.div(
        rx.el.div(
            rx.el.button(ph("microphone"), rx.cond(Lesson.rec_k == key, S.t["stop"], S.t["pr_word" if k == "w" else "pr_sent"]),
                         class_name=rx.cond(Lesson.rec_k == key, "prbtn on", "prbtn"), on_click=Lesson.rec(key), type="button"),
            rx.cond(w["sc" + k] != "", rx.el.button(ph("play"), S.t["pr_mine"], class_name="prbtn ghost", on_click=Lesson.play_mine(key), type="button")),
            rx.cond(w["sc" + k] != "", rx.el.span(w["sc" + k] + "%", class_name="prscore")),
            class_name="prrow",
        ),
        rx.cond(Lesson.rec_k == key, rx.el.div(rx.el.span(id="tt-live", class_name="zh"), class_name="prlive")),
        rx.cond(w["sc" + k] != "", rx.el.div(
            rx.el.span(rx.html(w["h" + k]), class_name="zh prchars"),
            rx.el.span(w["g" + k], class_name="prgrade"),
            rx.cond(w["n" + k] != "", rx.el.div(w["n" + k], class_name="prnote")),
            class_name="prres",
        )),
    )


def vcard(w: dict) -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.div(
                rx.el.div(
                    rx.el.div(w["w"], class_name="hw"),
                    rx.el.div(w["py"], " ", rx.el.span(w["pos"], class_name="muted"), class_name="py"),
                    rx.el.div(w["m"], class_name="m"),
                    rx.cond(w["hv"] != "", rx.el.div(S.t["hanviet"] + ": " + w["hv"], class_name="muted")),
                    style={"flex": "1"},
                ),
                spk(w["f"]),
                class_name="vtop",
            ),
            rx.cond(w["ex"] != "", rx.el.div(
                rx.el.div(rx.el.span(w["ex"], class_name="zh", style={"font_size": "15px"}), spk(w["ex"]), class_name="vex"),
                rx.el.div(w["ext"]),
                class_name="ex",
            )),
            style={"flex": "1", "min_width": "0"},
        ),
        class_name="vcard",
    )


def dline(d: dict) -> rx.Component:
    return rx.el.div(
        rx.el.div(d["sp"], class_name="who"),
        rx.el.div(rx.el.div(d["zh"], class_name="zh"), rx.el.div(d["tr"], class_name="tr"), style={"flex": "1"}),
        spk(d["zh"]),
        class_name="line",
    )


def rline(d: dict) -> rx.Component:
    return rx.el.div(rx.el.div(rx.el.div(d["zh"], class_name="zh"), rx.el.div(d["tr"], class_name="tr"), style={"flex": "1"}), spk(d["zh"]), class_name="line")


def gcard(g: dict) -> rx.Component:
    return rx.el.div(rx.el.div(g["p"], class_name="p"), rx.el.p(g["d"], style={"margin": "6px 0"}), rx.el.div(g["ex"], class_name="zh", style={"font_size": "18px"}), rx.el.div(g["ext"], class_name="muted"), class_name="gram")


def opt_btn(o: rx.Var, j: rx.Var, picked: rx.Var, ans: rx.Var, on_click, zh) -> rx.Component:
    cls = rx.cond(
        picked >= 0,
        rx.cond(j.to_string() == ans, "opt good", rx.cond(j == picked, "opt bad", "opt")),
        "opt",
    )
    return rx.el.button(o, class_name=rx.cond(zh, cls + " zh", cls), on_click=on_click, disabled=picked >= 0, type="button")


def quiz() -> rx.Component:
    q = Lesson.cur_q
    return rx.cond(
        Lesson.finished,
        rx.el.div(
            rx.el.h3(S.t["quiz_score"] + ": " + Lesson.score.to_string() + " / " + Lesson.q.length().to_string(), class_name="h2"),
            rx.el.p(rx.cond(Lesson.score * 10 >= Lesson.q.length() * 6, S.t["quiz_pass"], S.t["quiz_retry"]), class_name="lead mt-1", style={"margin": "8px auto"}),
            rx.el.div(rx.el.button(ph("arrow-clockwise"), S.t["again"], class_name="btn", on_click=Lesson.new_quiz), rx.el.a(S.t["back"], href="/", class_name="btn-2"), class_name="row", style={"justify_content": "center"}),
            class_name="qbox",
        ),
        rx.el.div(
            rx.el.div(rx.el.div(rx.el.i(style={"width": ((Lesson.qi * 100) / rx.cond(Lesson.q.length() > 0, Lesson.q.length(), 1)).to_string() + "%"}), class_name="bar", style={"flex": "1"}), rx.el.span((Lesson.qi + 1).to_string() + "/" + Lesson.q.length().to_string(), class_name="muted"), class_name="qtop"),
            rx.el.div(
                rx.el.div(rx.cond(q["zh"] == "1", "", S.t["pick_mean"]), class_name="k"),
                rx.el.div(q["q"], class_name=rx.cond(q["zh"] == "1", "mid", "big")),
                rx.cond(q["k"] != "", rx.el.div(q["k"], style={"color": "var(--zhu)", "margin_top": "6px"})),
                rx.el.div(spk(q["q"]), class_name="mt-2"),
                class_name="qbox",
            ),
            rx.el.div(rx.foreach(Lesson.cur_opts, lambda o, j: opt_btn(o, j, Lesson.picked, q["a"], Lesson.answer(j), q["zh"] == "1")), class_name="opts"),
            rx.cond(Lesson.picked >= 0, rx.el.div(rx.el.button(S.t["next"], ph("arrow-right"), class_name="btn", on_click=Lesson.next_q), class_name="row mt-2", style={"justify_content": "flex-end"})),
            class_name="qwrap",
        ),
    )


def lesson_page() -> rx.Component:
    x = Lesson.les
    return shell(
        rx.el.a(ph("arrow-left"), S.t["back"], href="/", class_name="btn-ghost", style={"display": "inline-flex", "gap": "6px", "align_items": "center", "text_decoration": "none", "margin_bottom": "10px"}),
        rx.el.section(
            rx.el.div(
                rx.el.span(x["seal"], class_name="seal", style={"width": "48px", "height": "48px", "font_size": "26px", "background": x["c"]}),
                rx.el.span(x["lv"] + " · " + x["cefr"] + " · " + x["no"], class_name="muted"),
                class_name="row",
            ),
            rx.el.h1(x["zh"], class_name="h1 mt-2"),
            rx.el.div(x["tr"], style={"font_size": "20px", "font_weight": "500"}),
            rx.cond(x["goal"] != "", rx.el.p(rx.el.b(S.t["goal"] + ": "), x["goal"], class_name="lead mt-1")),
            rx.el.div(
                rx.cond(x["done"] == "1",
                        rx.el.span(ph("seal-check"), S.t["done"], class_name="chip on"),
                        rx.el.button(ph("check"), S.t["mark_done"], class_name="btn-2", on_click=Lesson.mark_done)),
                class_name="row mt-2",
            ),
            class_name="lhead",
            style={"--lt": x["lt"]},
        ),
        rx.el.div(
            *[rx.el.button(ph(ic), S.t[k], class_name=rx.cond(Lesson.tab == t, "btn-2 on", "btn-2"), on_click=Lesson.set_tab(t)) for t, k, ic in TABS],
            class_name="tabs",
        ),
        rx.match(
            Lesson.tab,
            ("vocab", rx.el.div(rx.foreach(Lesson.vocab, vcard), class_name="vocab")),
            ("dialog", rx.cond(Lesson.dialog.length() > 0, rx.el.div(rx.foreach(Lesson.dialog, dline), class_name="card"), rx.el.p(S.t["no_text"], class_name="lead"))),
            ("read", rx.cond(Lesson.reading.length() > 0, rx.el.div(rx.foreach(Lesson.reading, rline), class_name="card"), rx.el.p(S.t["no_text"], class_name="lead"))),
            ("gram", rx.cond(Lesson.grammar.length() > 0, rx.el.div(rx.foreach(Lesson.grammar, gcard)), rx.el.p(S.t["no_text"], class_name="lead"))),
            ("quiz", quiz()),
            rx.fragment(),
        ),
    )


# ---------------- từ điển ----------------
def seg_item(s: dict) -> rx.Component:
    return rx.cond(
        s["known"] == "1",
        rx.el.span(rx.el.span(s["py"], class_name="p"), rx.el.span(s["t"], class_name="t"), rx.el.span(s["m"], class_name="m"), class_name="sg k", style={"--sc": s["c"]}, title=s["s"]),
        rx.el.span(rx.el.span("", class_name="p"), rx.el.span(s["t"], class_name="t"), class_name="sg"),
    )


def ritem(w: dict) -> rx.Component:
    return rx.el.div(
        rx.el.div(w["w"], class_name="zh"),
        rx.el.div(
            rx.el.div(rx.el.span(w["py"], style={"color": "var(--zhu)", "font_weight": "500"}), "  ", rx.el.span(w["pos"], class_name="muted"),
                      "  ", rx.el.span(w["lv"], class_name="lvtag", style={"background": w["c"]})),
            rx.el.div(w["m"], style={"margin_top": "3px"}),
            rx.el.div(
                rx.cond(w["s"] != w["f"], rx.el.span(S.t["simp"] + " " + w["s"] + "  ·  ")),
                rx.cond(w["hv"] != "", rx.el.span(S.t["hanviet"] + " " + w["hv"] + "  ·  ")),
                rx.el.span(w["zy"]),
                class_name="muted",
            ),
            rx.cond(w["ex"] != "", rx.el.div(rx.el.span(w["ex"], class_name="zh", style={"font_size": "16px"}), " — ", w["ext"], class_name="muted mt-1")),
        ),
        spk(w["f"]),
        class_name="ritem",
    )


EXAMPLES = ["學習", "dianying", "我想去夜市吃東西。"]


def dict_page() -> rx.Component:
    lookup_tools = rx.el.div(
        rx.el.button(ph("microphone"), rx.cond(Dict.mic == "zh", S.t["stop"], S.t["mic_zh"]), class_name=rx.cond(Dict.mic == "zh", "prbtn on", "prbtn"), on_click=Dict.listen("zh"), type="button"),
        rx.el.button(ph("microphone"), rx.cond(Dict.mic == "me", S.t["stop"], S.t["mic_me"]), class_name=rx.cond(Dict.mic == "me", "prbtn on", "prbtn"), on_click=Dict.listen("me"), type="button"),
        rx.upload.root(
            rx.el.span(ph("camera"), S.t["photo_lookup"], class_name="prbtn"),
            id="dictphoto", accept={"image/*": []}, max_files=1, multiple=False, no_drag=False,
            on_drop=Dict.upload(rx.upload_files(upload_id="dictphoto")), class_name="up-inline",
        ),
        rx.el.button(ph("pencil-simple-line"), S.t["hw_lookup"], class_name=rx.cond(Dict.hw_open, "prbtn on-soft", "prbtn"), on_click=Dict.toggle_hw, type="button"),
        rx.el.button(ph("translate"), S.t["lookup_sent"], class_name="btn", on_click=Dict.translate, disabled=Dict.loading | (Dict.query == ""), type="button", style={"margin_left": "auto"}),
        class_name="row mt-1 dict-tools",
    )
    sentence_view = rx.el.div(
        rx.cond(
            Dict.zh_out != "",
            rx.el.div(
                rx.el.div(Dict.zh_out, class_name="zh", style={"font_size": "30px", "line_height": "1.5"}),
                rx.el.div(Dict.py_out, style={"color": "var(--zhu)"}),
                rx.el.div(rx.el.button(ph("speaker-high"), S.t["listen"], class_name="btn-2", on_click=say_js(Dict.zh_out)), class_name="row mt-1"),
                class_name="card mt-2",
            ),
        ),
        rx.cond(
            Dict.seg.length() > 0,
            rx.el.div(
                rx.el.h3(S.t["analysis"], class_name="h3 mt-3 mb-2"),
                rx.el.div(rx.foreach(Dict.seg, seg_item), class_name="seg"),
                rx.cond(Dict.src_zh, rx.el.div(rx.el.button(ph("speaker-high"), S.t["listen"], class_name="btn-2", on_click=say_js(Dict.query)), class_name="row mt-1")),
            ),
        ),
        rx.cond(Dict.trans != "", rx.el.div(rx.el.h3(S.t["translation"], class_name="h3 mb-2"), rx.el.div(Dict.trans, class_name="trans"), class_name="card mt-2")),
        rx.cond(Dict.sent & (Dict.trans == "") & (Dict.zh_out == "") & ~Dict.loading, rx.el.p(ph("info"), " ", S.t["sent_hint"], class_name="muted mt-2")),
    )
    return shell(
        rx.el.div(rx.el.span("典", class_name="seal", style={"width": "54px", "height": "54px", "font_size": "30px"}),
                  rx.el.div(rx.el.h1(S.t["dict_t"], class_name="h2"), rx.el.p(S.t["dict_hint"], class_name="muted", style={"margin": "4px 0 0"})), class_name="row mb-2"),
        rx.el.div(
            ph("magnifying-glass"),
            rx.el.textarea(id="dictq", on_change=Dict.set_query.debounce(350), on_key_down=Dict.key, placeholder=S.t["dict_ph"], class_name="input", rows=2, aria_label=S.t["dict_t"]),
            class_name="dict-in",
        ),
        lookup_tools,
        rx.cond(Dict.hw_open, rx.el.div(
            rx.el.canvas(id="hwpad", width="300", height="300", class_name="pad hwpad"),
            rx.el.button(id="hwpad-go", on_click=Dict.hw_recognize, type="button", style={"display": "none"}, aria_hidden="true"),
            rx.el.div(
                rx.el.p(S.t["hw_hint"], class_name="muted", style={"margin": "0 0 8px"}),
                rx.el.div(rx.foreach(Dict.hw_cands, lambda c: rx.el.button(rx.el.span(c["c"], class_name="zh"), rx.el.small(c["p"]), class_name="hwc", on_click=Dict.hw_pick(c["c"]), type="button")), class_name="hwcands"),
                rx.el.button(ph("eraser"), S.t["clear"], class_name="btn-2 mt-2", on_click=Dict.hw_clear, type="button"),
                rx.el.p(S.t["hw_model"], class_name="muted small mt-2"),
                style={"flex": "1", "min_width": "200px"},
            ),
            class_name="hwbox mt-2",
        )),
        rx.cond(Dict.mic != "", rx.el.p(rx.el.span(id="tt-live", class_name="zh", style={"font_size": "20px"}), class_name="muted mt-1")),
        rx.cond(Dict.img_url != "", rx.el.div(rx.el.img(src=Dict.img_url, alt="", class_name="dict-photo"), rx.cond(Dict.img_busy, rx.el.span(S.t["photo_reading"], class_name="muted")), class_name="row mt-2", style={"align_items": "center"})),
        rx.el.div(*[rx.el.button(e, class_name="chip zh" if re.search(r"[\u4e00-\u9fff]", e) else "chip", on_click=[rx.set_value("dictq", e), Dict.set_query(e)]) for e in EXAMPLES],
                  rx.el.button(S.t["ex_sent"], class_name="chip", on_click=[rx.set_value("dictq", S.t["ex_sent"]), Dict.set_query(S.t["ex_sent"])]), class_name="row mt-2"),
        busy(Dict.loading),
        err_text(Dict.err),
        sentence_view,
        rx.cond(
            Dict.rows.length() > 0,
            rx.el.div(rx.el.h3(S.t["results"], class_name="h3 mt-3 mb-2"), rx.el.div(rx.foreach(Dict.rows, ritem), class_name="res")),
            rx.cond((Dict.query != "") & ~Dict.sent, rx.el.p(S.t["no_result"], class_name="muted mt-2")),
        ),
        rx.el.p(S.t["sources"], class_name="muted mt-3"),
    )
