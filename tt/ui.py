"""Thành phần giao diện dùng chung: icon, con dấu, khung trang, cây mai, song cửa."""

from __future__ import annotations

import json
import math

import reflex as rx

from .state import S


def ph(name: str | rx.Var, size: int | None = None, cls: str = "") -> rx.Component:
    style = {"font_size": f"{size}px"} if size else {}
    if isinstance(name, rx.Var):
        return rx.el.i(class_name="ph-light ph-" + name.to(str) + (" " + cls if cls else ""), style=style, aria_hidden="true")
    return rx.el.i(class_name=f"ph-light ph-{name} {cls}".strip(), style=style, aria_hidden="true")


def seal(ch, size: int = 40, color: str | rx.Var = "var(--zhu)", outline: bool = False) -> rx.Component:
    style = {"width": f"{size}px", "height": f"{size}px", "font_size": f"{int(size * 0.56)}px"}
    if outline:
        style |= {"color": color, "border_color": color}
    else:
        style |= {"background": color}
    return rx.el.span(ch, class_name="seal-o" if outline else "seal", style=style)


def say_js(text) -> rx.event.EventSpec:
    if isinstance(text, rx.Var):
        return rx.call_script("window.tt.say(" + text.to_string() + ")")
    return rx.call_script(f"window.tt.say({json.dumps(text, ensure_ascii=False)})")


def spk(text, big: bool = False) -> rx.Component:
    return rx.el.button(ph("speaker-high"), class_name="spk big" if big else "spk", on_click=say_js(text), aria_label="Play", type="button")


LOGO = (
    '<svg class="logo" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<rect x="4" y="9" width="52" height="50" rx="10" fill="#fff"/>'
    '<path d="M4 19a10 10 0 0 1 10-10h32a10 10 0 0 1 10 10v5H4z" fill="#6e7dca"/>'
    '<rect x="16" y="3" width="6" height="13" rx="3" fill="#3d4985"/><rect x="38" y="3" width="6" height="13" rx="3" fill="#3d4985"/>'
    '<text x="30" y="50" text-anchor="middle" font-size="28" font-weight="900" fill="#2e2b39" font-family="system-ui, sans-serif">天</text>'
    '<circle cx="51" cy="52" r="10" fill="#fff"/><circle cx="51" cy="52" r="7.6" fill="#62b088"/>'
    '<path d="M47.4 52.2l2.6 2.6 4.6-4.8" stroke="#fff" stroke-width="2.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>'
)


NAV = [("/", "學", "nav_learn"), ("/dict", "典", "nav_dict"), ("/garden", "樹", "nav_garden"), ("/tutor", "師", "nav_tutor"), ("/exam", "考", "nav_exam")]


def _nav_link(route: str, ch: str, key: str, mobile: bool = False) -> rx.Component:
    path = S.router.url.path
    on = (path == route) if route == "/" else (path.to(str).startswith(route))
    cls = rx.cond(on | ((route == "/") & path.to(str).startswith("/lesson")), "on", "")
    return rx.el.a(rx.el.span(ch, class_name="nseal"), rx.el.span(S.t[key]), href=route, class_name=cls)


def _acc_btn() -> rx.Component:
    """Nút tài khoản trên thanh đầu: ảnh đại diện khi đã đăng nhập, biểu tượng người khi chưa."""
    return rx.el.a(
        rx.cond(
            S.avatar != "",
            rx.el.img(src=S.avatar, alt="", class_name="acc-av", referrer_policy="no-referrer"),
            ph(rx.cond(S.signed_in, "user-circle-check", "user-circle"), 26),
        ),
        rx.cond(S.sync_state == "err", rx.el.span(class_name="acc-warn")),
        href="/account", class_name="acc-btn", aria_label=S.t["nav_acc"], title=S.t["nav_acc"],
    )


def footer() -> rx.Component:
    return rx.el.footer(
        rx.el.div(
            rx.el.span("天天華語 · ", S.t["foot"]),
            rx.el.nav(
                rx.el.a(S.t["nav_acc"], href="/account"),
                rx.el.a(S.t["privacy"], href="/privacy"),
                rx.el.a(S.t["terms"], href="/terms"),
                rx.el.button(ph("download-simple"), S.t["install"], id="tt-install", class_name="btn-ghost", type="button", on_click=rx.call_script("window.tt.install()")),
            ),
            class_name="foot-in",
        ),
        class_name="tt-foot",
    )


def shell(*children, **props) -> rx.Component:
    from .i18n import LANGS

    return rx.fragment(
        rx.el.a(S.t["skip"], href="#main", class_name="skip"),
        rx.el.header(
            rx.el.div(
                rx.el.a(
                    rx.html(LOGO),
                    rx.el.div(rx.el.div("天天華語", class_name="brand-name"), rx.el.div(S.t["sub"], class_name="brand-sub")),
                    href="/",
                    class_name="brand",
                ),
                rx.el.nav(*[_nav_link(*n) for n in NAV], class_name="nav", aria_label="Main"),
                rx.el.select(
                    *[rx.el.option(name, value=code) for code, name in LANGS],
                    value=S.lang,
                    on_change=S.set_lang,
                    class_name="lang",
                    aria_label="Language",
                ),
                rx.cond(S.cloud_on, _acc_btn()),
                class_name="tt-top-in",
            ),
            class_name="tt-top",
        ),
        rx.el.main(*children, id="main", class_name="page-wrap fade-in", **props),
        footer(),
        rx.el.nav(*[_nav_link(*n, mobile=True) for n in NAV], class_name="tabbar", aria_label="Main"),
    )


def busy(cond) -> rx.Component:
    return rx.cond(cond, rx.el.div(ph("circle-notch"), S.t["busy"], class_name="busy"))


def err_text(v: rx.Var) -> rx.Component:
    return rx.cond(v != "", rx.el.p(v, class_name="err"))


# ---------- song cửa (窗花) ----------
def lattice_svg(w: int = 420, h: int = 330, color: str = "#a97b4f", cell: int = 56, op: float = 0.9) -> str:
    """Hoa văn 步步錦 (bộ bộ cẩm) — song cửa gỗ truyền thống."""
    c = cell
    p = (
        f'<pattern id="bbj{c}" width="{c}" height="{c}" patternUnits="userSpaceOnUse">'
        f'<g fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="square">'
        f'<rect x="1" y="1" width="{c-2}" height="{c-2}"/>'
        f'<path d="M{c*0.25} 1V{c*0.36}H1M{c*0.75} 1V{c*0.36}H{c-1}M{c*0.25} {c-1}V{c*0.64}H1M{c*0.75} {c-1}V{c*0.64}H{c-1}"/>'
        f'<rect x="{c*0.36}" y="{c*0.25}" width="{c*0.28}" height="{c*0.5}"/>'
        f"</g></pattern>"
    )
    return (
        f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        f"<defs>{p}</defs><rect width='{w}' height='{h}' fill='url(#bbj{c})' opacity='{op}'/></svg>"
    )


# ---------- cây mai (梅) trong chậu sứ ----------
def _blossom(x: float, y: float, r: float, rot: float = 0) -> str:
    pet = "".join(
        f'<circle cx="{x + r*math.cos(math.radians(rot+k*72)):.1f}" cy="{y + r*math.sin(math.radians(rot+k*72)):.1f}" r="{r*0.78:.1f}" fill="#fbe9ec" stroke="#e9b7c0" stroke-width="0.8"/>'
        for k in range(5)
    )
    return pet + f'<circle cx="{x}" cy="{y}" r="{r*0.45:.1f}" fill="#c8323c"/><circle cx="{x}" cy="{y}" r="{r*0.18:.1f}" fill="#f3c34c"/>'


def _bud(x, y, r=4.2):
    return f'<ellipse cx="{x}" cy="{y}" rx="{r*0.8}" ry="{r}" fill="#d4566a"/><path d="M{x-2} {y+r-1}q2 2 4 0" stroke="#5d3b2a" stroke-width="1.5" fill="none"/>'


def _plum(x, y, r=7):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="#a8b947"/><circle cx="{x-2}" cy="{y-2.5}" r="{r*0.3}" fill="#e3ea9e" opacity=".8"/><path d="M{x} {y-r}l1 -4" stroke="#5d3b2a" stroke-width="1.6"/>'


def _leaf(x, y, ang, s=1.0, col="#5e9a6f"):
    return f'<path transform="translate({x} {y}) rotate({ang}) scale({s})" d="M0 0C6-9 18-9 24 0C18 6 6 6 0 0Z" fill="{col}"/>'


BR = "#4a3326"
BRANCHES = [
    "M150 232C150 205 146 186 152 165C157 147 150 128 156 108",
    "M152 168C136 158 118 156 104 140",
    "M154 140C170 130 186 128 200 114",
    "M156 108C150 92 142 84 132 72",
    "M156 112C166 98 176 92 188 86",
    "M118 150C110 140 106 128 98 120",
    "M184 124C196 118 206 104 214 98",
]
TIPS = [(104, 140), (200, 114), (132, 72), (188, 86), (98, 120), (214, 98), (156, 104), (120, 148), (176, 130), (144, 88)]


def plant_svg(stage: int, wilt: bool = False) -> str:
    pot = (
        # kệ gỗ
        '<rect x="70" y="268" width="160" height="10" rx="3" fill="#a97b4f"/><rect x="84" y="278" width="10" height="16" fill="#8c6440"/><rect x="206" y="278" width="10" height="16" fill="#8c6440"/>'
        # chậu sứ trắng xanh
        '<path d="M96 222H204L192 268H108Z" fill="#f4f1ea" stroke="#2f4a6d" stroke-width="2"/>'
        '<rect x="92" y="216" width="116" height="10" rx="4" fill="#f4f1ea" stroke="#2f4a6d" stroke-width="2"/>'
        '<path d="M104 236H196M108 256H192" stroke="#2f4a6d" stroke-width="1.6"/>'
        '<path d="M118 246q8-8 16 0t16 0t16 0t16 0" stroke="#2f4a6d" stroke-width="1.6" fill="none"/>'
        '<ellipse cx="150" cy="221" rx="54" ry="4" fill="#6b4a34"/>'
    )
    g = ""
    if stage == 0:
        g = '<ellipse cx="150" cy="216" rx="7" ry="4.5" fill="#8c6440"/><path d="M146 215q4-3 8 0" stroke="#c9a57a" stroke-width="1.2" fill="none"/>'
    elif stage == 1:
        g = '<path d="M150 220C150 210 150 204 151 198" stroke="#5e9a6f" stroke-width="3" fill="none"/>' + _leaf(151, 198, -150, 0.7) + _leaf(151, 198, -30, 0.7)
    elif stage == 2:
        g = '<path d="M150 220C149 200 152 186 150 168" stroke="#4f7d55" stroke-width="3.5" fill="none"/>'
        g += _leaf(150, 196, -160, 0.8) + _leaf(150, 190, -20, 0.8) + _leaf(150, 176, -150, 0.9) + _leaf(150, 170, -30, 0.9) + _leaf(150, 168, -95, 0.7)
    else:
        n = {3: 5, 4: 7, 5: 7, 6: 7}[stage]
        widths = [9, 5, 5, 4, 4, 3, 3]
        g = "".join(f'<path d="{BRANCHES[i]}" stroke="{BR}" stroke-width="{widths[i]}" fill="none" stroke-linecap="round"/>' for i in range(n))
        tips = TIPS[: {3: 4, 4: 7, 5: 10, 6: 10}[stage]]
        if stage == 3:
            g += "".join(_leaf(x, y, a, 0.6) for (x, y), a in zip(tips, [-160, -20, -120, -40]))
            g += "".join(_leaf(x, y, a, 0.5) for x, y, a in [(126, 152, -150), (176, 128, -30), (146, 92, -130), (168, 100, -40), (152, 150, -60)])
        if stage == 4:
            g += "".join(_bud(x, y) for x, y in tips)
        if stage >= 5:
            g += "".join(_blossom(x, y, 7.5, i * 23) for i, (x, y) in enumerate(tips))
            g += "".join(_bud(x + 9, y + 7, 3.4) for x, y in tips[:5])
            g += "".join(_blossom(x, y, 5.5, i * 31) for i, (x, y) in enumerate([(128, 158), (170, 122), (140, 100), (196, 106), (112, 134)]))
        if stage == 6:
            g += "".join(_plum(x, y + 12) for x, y in [(104, 140), (200, 114), (132, 76), (188, 90), (166, 132), (120, 154)])
    flt = ' style="filter:grayscale(.55) brightness(.95)"' if wilt else ""
    return f'<svg class="plant" viewBox="40 40 220 260" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="plant"{flt}>{pot}{g}</svg>'


PLANTS = [plant_svg(i) for i in range(7)]
PLANTS_WILT = [plant_svg(i, True) for i in range(7)]


def plant(stage: rx.Var, wilt: rx.Var) -> rx.Component:
    return rx.cond(
        wilt,
        rx.match(stage, *[(i, rx.html(PLANTS_WILT[i])) for i in range(7)], rx.html(PLANTS_WILT[0])),
        rx.match(stage, *[(i, rx.html(PLANTS[i])) for i in range(7)], rx.html(PLANTS[0])),
    )
