"""Exercise the published files under a project subpath with Chrome."""

import io
import json
import threading
import zipfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright


def check_site():
    class Handler(SimpleHTTPRequestHandler):
        def translate_path(self, path):
            # Restrict the local server to built assets.
            root = Path("site").resolve()
            file = (root / path.split("?")[0].removeprefix("/hackfloor/")).resolve()
            return str(file) if file.is_relative_to(root) else str(root / "404-missing")

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        url = f"http://127.0.0.1:{server.server_port}/hackfloor/"
        for width in (1366, 390, 320):
            page.set_viewport_size({"width": width, "height": 844})
            page.goto(url)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            for answer, expected in (
                ("42", ["1.00", "1.00"]),
                ("24", ["0.00", "0.00"]),
                ("list", ["1.00", "0.00"]),
                ("", ["0.00", "0.00"]),
            ):
                page.locator(f'[data-answer="{answer}"]').click()
                assert page.locator("output").all_inner_texts() == expected
            page.locator("input").fill(" 42 ")
            page.locator("form button").click()
            assert page.locator("output").all_inner_texts() == ["1.00", "1.00"]
        for link in page.locator("a").all():
            path = link.get_attribute("href")
            if not path.startswith("https://"):
                response = page.request.get(url + path)
                assert response.ok, path
                if path.endswith(".json"):
                    assert json.loads(response.body())["summary"]["tasks"] == 12
        for width in (1366, 390, 320):
            page.set_viewport_size({"width": width, "height": 844})
            for route in ("quickstart", "regression", "troubleshooting", "cli", "evidence"):
                response = page.goto(f"{url}{route}/")
                assert response.ok, route
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                    route,
                    width,
                )
                if route == "regression":
                    for flavor, fn in (("TRL", "accuracy"), ("Plain Python", "reward")):
                        page.locator(".tabbed-labels label").get_by_text(
                            flavor, exact=True
                        ).first.click()
                        blocks = page.locator(".tabbed-block:visible pre code").all_text_contents()
                        assert len(blocks) == 4 and all(
                            f"def {fn}(" in block or f"rewards.py:{fn} " in block
                            for block in blocks
                        ), blocks
                if route == "evidence":
                    assert page.locator("video").get_attribute("controls") is not None
        archive = page.request.get(url + "assets/grader-examples.zip")
        assert archive.ok
        with zipfile.ZipFile(io.BytesIO(archive.body())) as examples:
            for folder, fn in (("plain", "reward"), ("trl", "accuracy")):
                assert examples.read(folder + "/rewards.py").startswith(f"def {fn}(".encode())
                rows = examples.read(folder + "/rows.jsonl").splitlines()
                assert [json.loads(row)["answer"] for row in rows] == ["42", "63"]
        assert not errors, errors
        browser.close()
        server.shutdown()


if __name__ == "__main__":
    check_site()
