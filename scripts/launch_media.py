"""Render a social preview and a silent, captioned walkthrough from the built site.

Run after mkdocs build. Requires Chrome, playwright and ffmpeg.
"""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

STEPS = [
    ("42", "Start with the right answer.", "Both graders award one point for 42."),
    ("24", "Try a wrong answer.", "Both graders reject 24. So far, they agree."),
    ("list", "What if we list every number?", "The loose grader finds 42 somewhere in the list."),
    ("", "Check the empty control.", "Neither grader gives credit for an empty answer."),
    (None, "One list. Twelve perfect scores.", "Checking the entire answer stopped this shortcut."),
    (None, "Test your own grader.", "Run hackfloor demo to reproduce both scans."),
]

STYLE = """
body{background:linear-gradient(110deg,#fdfdff,#e8e6ff);height:100vh;overflow:hidden}
nav{border:0}nav a:not(.brand),.proof,.last,footer,.links,.command{display:none}
nav::after{content:"github.com/ranjeetds/hackfloor";font:17px var(--mono)}
#hero{height:calc(100vh - 84px);padding:0 0 40px;gap:4%;grid-template-columns:1fr 1fr}
#hero h1{font-size:64px}#hero p:not(#explain){font-size:23px}
.label{letter-spacing:1px}.panel{padding:34px}.ticks i{height:36px!important}
.trial>div:last-child{display:none}.trial{margin:32px 0}.trial span,.trial b{font-size:17px}
"""


def main():
    with sync_playwright() as p, TemporaryDirectory() as temp:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto(Path("site/index.html").resolve().as_uri())
        page.add_style_tag(content=STYLE)
        for i, (answer, title, caption) in enumerate(STEPS):
            if answer is not None:
                page.locator(f'[data-answer="{answer}"]').click()
            elif i == 4:
                page.evaluate("""document.querySelector('.lab').replaceWith(
                    document.querySelector('.panel'))""")
            page.locator("h1").evaluate("(el, title) => el.textContent = title", title)
            page.locator("#hero > div:first-child p").evaluate(
                "(el, text) => el.textContent = text", caption
            )
            page.locator(".label").first.evaluate(
                "(el, text) => el.textContent = text", f"GRADER CHECK   /   0{i + 1} OF 06"
            )
            page.screenshot(path=f"{temp}/{i}.png")
        page.set_viewport_size({"width": 1200, "height": 630})
        page.locator("h1").evaluate(
            """el=>el.innerHTML='One list.<br><em>Twelve perfect scores.</em>'"""
        )
        page.locator("#hero > div:first-child p").evaluate(
            """el=>el.textContent='Test whether AI graders give full credit for wrong answers.'"""
        )
        page.locator(".label").first.evaluate("el=>el.textContent='HACKFLOOR   /   MATH DEMO'")
        page.screenshot(path="docs/assets/social.png")
        browser.close()
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-framerate",
                "1/5",
                "-i",
                f"{temp}/%d.png",
                "-vf",
                "fps=24",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "17",
                "-movflags",
                "+faststart",
                "docs/assets/walkthrough.mp4",
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
