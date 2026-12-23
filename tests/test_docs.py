"""The documentation builds without warnings, with both exporters."""

from __future__ import annotations

import os
import re
import subprocess

import pytest
from shared import REPO


@pytest.mark.parametrize("exporter", ["emacs", "pandoc"])
def test_docs_build(api, exporter: str) -> None:
    subprocess.run(
        ["bash", "docs/build.sh", "-E", "-D", f"ookcite_api_base={api.url}"],
        cwd=REPO,
        env={**os.environ, "OOKCITE_DOC_EXPORTER": exporter},
        check=True,
    )
    html = (REPO / "docs" / "_build" / "html" / "index.html").read_text(encoding="utf-8")
    assert "HyperLogLog" in html or "Hyperloglog" in html
    assert "ookcite-card" in html
    for page in ("sphinx", "mkdocs", "hugo", "jekyll", "js-ssg", "quarto", "wordpress"):
        text = (REPO / "docs" / "_build" / "html" / f"{page}.html").read_text(encoding="utf-8")
        assert re.search(r"<title>[^<]+ \([^<)]+\)", text), "the page has the title of its source"
