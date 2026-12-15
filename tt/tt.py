"""天天華語 Tiantian Chinese — ứng dụng web viết bằng Python (Reflex)."""

import reflex as rx

from .exam import exam_page
from .garden import Garden, garden_page, path_page, session_page
from .pages_learn import dict_page, home, lesson_page
from .pages_more import account_page, legal_page
from .state import Home, Lesson, S
from .tutor import Tutor, tutor_page

DESC = "Học tiếng Hoa phồn thể và luyện thi TOCFL mỗi ngày: 112 bài học, từ điển, thử thách Trồng cây, gia sư AI nói chuyện trực tiếp, chấm phát âm và đề thi thử."

app = rx.App(
    stylesheets=["/fonts/fonts.css", "/ph/style.css", "/tt.css"],
    head_components=[
        rx.el.script(src="/tt.js"),
        rx.el.meta(name="theme-color", content="#6e7dca"),
        rx.el.meta(name="description", content=DESC),
        rx.el.meta(name="apple-mobile-web-app-capable", content="yes"),
        rx.el.meta(name="apple-mobile-web-app-title", content="天天華語"),
        rx.el.meta(property="og:title", content="天天華語 Tiantian Chinese"),
        rx.el.meta(property="og:description", content=DESC),
        rx.el.meta(property="og:image", content="/icons/icon-512.png"),
        rx.el.link(rel="manifest", href="/manifest.webmanifest"),
        rx.el.link(rel="icon", href="/icon.png"),
        rx.el.link(rel="apple-touch-icon", href="/icons/apple-180.png"),
    ],
)


def _p(component, route: str, title: str, on_load=None):
    loads = [S.boot] + ([on_load] if on_load else [])
    app.add_page(component, route=route, title=f"天天華語 · {title}" if title else "天天華語 Tiantian Chinese", description=DESC, on_load=loads)


_p(lesson_page, "/lesson/[lid]", "Bài học", Lesson.on_load)
_p(home, "/", "", Home.first_run)
_p(dict_page, "/dict", "Từ điển")
_p(garden_page, "/garden", "Trồng cây", Garden.load_coach)
_p(session_page, "/garden/session", "Buổi học", Garden.session_load)
_p(path_page, "/garden/path", "Lộ trình riêng")
_p(tutor_page, "/tutor", "Gia sư AI", Tutor.on_load)
_p(exam_page, "/exam", "Thi thử")
_p(account_page, "/account", "Tài khoản")
_p(legal_page("privacy"), "/privacy", "Quyền riêng tư")
_p(legal_page("terms"), "/terms", "Điều khoản")
