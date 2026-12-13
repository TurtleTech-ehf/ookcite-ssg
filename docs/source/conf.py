"""Sphinx configuration for ookcite-ssg documentation (generated from docs/orgmode/)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "packages" / "sphinx-ookcite" / "src"))

project = "ookcite-ssg"
author = "Rohit Goswami"
copyright = '2026, <a href="https://turtletech.us">TurtleTech ehf.</a>'
release = "0.1.0"

extensions = [
    "sphinx_ookcite",
]

ookcite_collections = {
    "antics": "y5LhzzlOEYdo",
    "femtolab": "MIBWB7dXfZki",
}

html_theme = "shibuya"
html_static_path = ["_static"]
html_theme_options = {
    "accent_color": "teal",
    "dark_code": True,
    "github_url": "https://github.com/TurtleTech-ehf/ookcite-ssg",
    "nav_links": [
        {"title": "OokCite", "url": "https://ookcite.turtletech.us/", "external": True},
        {"title": "TurtleTech", "url": "https://turtletech.us/", "external": True},
    ],
}
