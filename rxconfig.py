import reflex as rx

config = rx.Config(
    app_name="tt",
    telemetry_enabled=False,
    show_built_with_reflex=False,
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.RadixThemesPlugin(theme=rx.theme(appearance="light", has_background=False, accent_color="purple", radius="large")),
    ],
)
