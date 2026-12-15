"""Hướng dẫn lần đầu, tài khoản, điều khoản và quyền riêng tư."""

from __future__ import annotations

import json
import os
import re

import reflex as rx

from . import cloud, data
from .i18n import LANGS
from .legal import LEGAL
from .state import S
from .ui import err_text, ph, seal, shell

CONTACT = os.getenv("TT_CONTACT", "")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Welcome(S):
    step: int = 0
    w_lv: str = "0"
    w_pace: str = "20"

    @rx.event
    def pick_lang(self, v: str):
        self.lang = v if v in dict(LANGS) else "vi"
        self.step = 1

    @rx.event
    def pick_lv(self, v: str):
        self.w_lv = v
        self.step = 2

    @rx.event
    def go_place(self):
        self.onb = "1"
        return rx.redirect("/garden/path")

    @rx.event
    def pick_pace(self, v: str):
        self.w_pace = v
        st = self._ch()
        st["lv"], st["pace"] = int(self.w_lv), int(v)
        st.setdefault("W", {})
        self._save_ch(st)
        self.cur_lv = self.w_lv
        if cloud.ENABLED:
            self.step = 3
            return None
        return Welcome.finish

    @rx.event
    def back(self):
        self.step = max(0, self.step - 1)

    @rx.event
    def finish(self):
        self.onb = "1"
        return rx.redirect("/")


class Account(S):
    addr: str = ""
    sent: bool = False
    a_err: str = ""
    confirm_del: bool = False
    working: bool = False

    @rx.event
    def set_addr(self, v: str):
        self.addr, self.a_err = v.strip(), ""

    @rx.event
    def send_link(self, form: dict | None = None):
        if not EMAIL_RE.match(self.addr):
            self.a_err = self._tx("acc_bad_email")
            return None
        self.working = True
        return rx.call_script(f"window.tt.auth.email({json.dumps(self.addr)})", callback=Account.link_cb)

    @rx.event
    def link_cb(self, r: str):
        self.working = False
        if r == "ok":
            self.sent = True
        else:
            self.a_err = self._tx("acc_link_err")

    @rx.event
    def ask_delete(self):
        self.confirm_del = not self.confirm_del

    @rx.event
    def delete_all(self):
        self.working = True
        return rx.call_script("window.tt.auth.token()", callback=Account.delete_cb)

    @rx.event(background=True)
    async def delete_cb(self, token: str):
        ok = True
        if token:
            try:
                await cloud.delete_me(token)
            except cloud.CloudError:
                ok = False
        async with self:
            self.working, self.confirm_del = False, False
            if not ok:
                self.a_err = self._tx("acc_del_err")
                return
            self.done_raw, self.ch_raw, self.place_raw, self.cur_lv = "[]", "{}", "", "0"
            self.email, self.uname, self.avatar, self._uid, self.sync_state = "", "", "", "", ""
        yield rx.call_script("window.tt.auth.signOut()")
        yield rx.toast(self._tx("acc_deleted"))

    @rx.event
    def clear_local(self):
        self.done_raw, self.ch_raw, self.place_raw, self.cur_lv = "[]", "{}", "", "0"
        return rx.redirect("/")


# ---------------- giao diện ----------------
def _step_dots() -> rx.Component:
    return rx.el.div(*[rx.el.span(class_name=rx.cond(Welcome.step >= i, "dot on", "dot")) for i in range(4 if cloud.ENABLED else 3)], class_name="dots", aria_hidden="true")


def welcome_page() -> rx.Component:
    lv_btn = lambda i: rx.el.button(  # noqa: E731
        seal(data.LEVEL_SEAL[i], 36, data.LEVEL_COLORS[i][0]),
        rx.el.div(rx.el.b(data.LEVELS[str(i)]["cefr"]), rx.el.div(S.t[f"wl_lv{i}"], class_name="muted")),
        class_name="wopt", on_click=Welcome.pick_lv(str(i)),
    )
    steps = rx.match(
        Welcome.step,
        (0, rx.el.div(
            rx.el.h1("歡迎 · Welcome", class_name="h1"),
            rx.el.p(S.t["wl_lang"], class_name="lead"),
            rx.el.div(*[rx.el.button(rx.el.b(name), class_name="wopt", on_click=Welcome.pick_lang(code)) for code, name in LANGS], class_name="wgrid"),
        )),
        (1, rx.el.div(
            rx.el.h1(S.t["wl_lv_t"], class_name="h1"),
            rx.el.p(S.t["wl_lv_d"], class_name="lead"),
            rx.el.div(*[lv_btn(i) for i in range(7)], class_name="wgrid"),
            rx.el.button(ph("compass"), S.t["wl_place"], class_name="btn-2 mt-2", on_click=Welcome.go_place),
        )),
        (2, rx.el.div(
            rx.el.h1(S.t["wl_pace_t"], class_name="h1"),
            rx.el.p(S.t["wl_pace_d"], class_name="lead"),
            rx.el.div(*[rx.el.button(rx.el.b(f"{n}"), rx.el.div(S.t[f"wl_pace{n}"], class_name="muted"), class_name="wopt", on_click=Welcome.pick_pace(str(n))) for n in (10, 20, 30)], class_name="wgrid"),
        )),
        rx.el.div(
            rx.el.h1(S.t["wl_acc_t"], class_name="h1"),
            rx.el.p(S.t["wl_acc_d"], class_name="lead"),
            signin_box(),
            rx.el.button(S.t["wl_skip"], class_name="btn-ghost mt-2", on_click=Welcome.finish),
        ),
    )
    return shell(
        rx.el.section(
            rx.el.img(src="/bear.svg", alt="", class_name="wbear"),
            _step_dots(),
            steps,
            rx.cond(Welcome.step > 0, rx.el.button(ph("arrow-left"), S.t["back"], class_name="btn-ghost mt-2", on_click=Welcome.back)),
            class_name="welcome card",
        ),
    )


def signin_box() -> rx.Component:
    return rx.cond(
        S.signed_in,
        rx.el.div(ph("check-circle", 22), " ", S.t["acc_in_as"], " ", rx.el.b(S.email), class_name="ok-t"),
        rx.el.div(
            rx.el.button(rx.html(GOOGLE_G), S.t["acc_google"], class_name="gbtn", on_click=S.sign_google, type="button"),
            rx.el.div(rx.el.span(S.t["acc_or"]), class_name="or"),
            rx.cond(
                Account.sent,
                rx.el.p(ph("envelope-simple-open"), " ", S.t["acc_sent"], class_name="ok-t"),
                rx.el.form(
                    rx.el.label(S.t["acc_email"], html_for="acc-email", class_name="muted"),
                    rx.el.div(
                        rx.el.input(id="acc-email", name="email", type="email", autocomplete="email", placeholder="you@example.com", on_change=Account.set_addr.debounce(300), class_name="input"),
                        rx.el.button(S.t["acc_send"], class_name="btn", type="submit", disabled=Account.working),
                        class_name="row", style={"flex_wrap": "nowrap"},
                    ),
                    on_submit=Account.send_link, class_name="mt-1",
                ),
            ),
            err_text(Account.a_err),
            rx.el.p(S.t["acc_note"], class_name="muted small"),
            class_name="signin",
        ),
    )


GOOGLE_G = '<svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/><path fill="#FF3D00" d="m6.3 14.7 6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-7.9l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z"/></svg>'


def account_page() -> rx.Component:
    signed = rx.el.div(
        rx.el.div(
            rx.cond(S.avatar != "", rx.el.img(src=S.avatar, alt="", class_name="avatar", referrer_policy="no-referrer"), rx.el.div(ph("user", 28), class_name="avatar")),
            rx.el.div(rx.el.b(rx.cond(S.uname != "", S.uname, S.email)), rx.el.div(S.email, class_name="muted")),
            class_name="row", style={"align_items": "center", "gap": "14px"},
        ),
        rx.el.p(
            ph(rx.match(S.sync_state, ("ok", "cloud-check"), ("busy", "cloud-arrow-up"), ("err", "cloud-warning"), "cloud")),
            " ",
            rx.match(S.sync_state, ("ok", S.t["acc_synced"] + " " + S.sync_at), ("busy", S.t["acc_syncing"]), ("err", S.t["acc_sync_err"]), S.t["acc_synced"]),
            class_name="muted mt-2",
        ),
        rx.el.div(
            rx.el.button(ph("arrows-clockwise"), S.t["acc_sync"], class_name="btn-2", on_click=S.sync_now),
            rx.el.button(ph("sign-out"), S.t["acc_out"], class_name="btn-2", on_click=S.sign_out),
            class_name="row mt-2",
        ),
        rx.el.hr(class_name="hr"),
        rx.el.h3(S.t["contrib_t"], class_name="h3"),
        rx.el.label(
            rx.el.input(type="checkbox", checked=S.contrib == "1", on_change=S.set_contrib, class_name="tgl"),
            rx.el.span(S.t["contrib_on"]),
            class_name="row", style={"align_items": "center", "gap": "10px", "cursor": "pointer"},
        ),
        rx.el.p(S.t["contrib_d"], class_name="muted small"),
        rx.el.hr(class_name="hr"),
        rx.el.h3(S.t["acc_danger"], class_name="h3"),
        rx.el.p(S.t["acc_del_d"], class_name="muted"),
        rx.cond(
            Account.confirm_del,
            rx.el.div(
                rx.el.p(S.t["acc_del_sure"], class_name="err"),
                rx.el.button(S.t["acc_del_yes"], class_name="btn danger", on_click=Account.delete_all, disabled=Account.working),
                rx.el.button(S.t["cancel"], class_name="btn-ghost", on_click=Account.ask_delete),
                class_name="row",
            ),
            rx.el.button(ph("trash"), S.t["acc_del"], class_name="btn-2 danger-t", on_click=Account.ask_delete),
        ),
        err_text(Account.a_err),
    )
    return shell(
        rx.el.section(
            rx.el.h1(S.t["acc_t"], class_name="h1"),
            rx.cond(
                S.cloud_on,
                rx.el.div(rx.cond(S.signed_in, signed, rx.el.div(rx.el.p(S.t["wl_acc_d"], class_name="lead"), signin_box())), class_name="card"),
                rx.el.div(rx.el.p(ph("info"), " ", S.t["acc_off"]), class_name="card"),
            ),
            rx.el.div(
                rx.el.h3(S.t["acc_device"], class_name="h3"),
                rx.el.p(S.t["acc_device_d"], class_name="muted"),
                rx.el.button(ph("arrow-counter-clockwise"), S.t["acc_reset"], class_name="btn-2", on_click=Account.clear_local),
                class_name="card mt-2",
            ),
            class_name="narrow",
        ),
    )


def legal_page(kind: str):
    def page() -> rx.Component:
        doc = rx.match(S.lang, *[(lg, rx.html(LEGAL[kind].get(lg) or LEGAL[kind]["en"])) for lg, _ in LANGS], rx.html(LEGAL[kind]["en"]))
        return shell(rx.el.article(doc, class_name="legal card narrow"))

    return page
