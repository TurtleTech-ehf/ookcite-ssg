"""An error page with status 200 in place of the answer is no answer."""

from __future__ import annotations

from pathlib import Path

import pytest
from mkdocs_ookcite.renderer import fetch_collection_bundle
from sphinx_ookcite.client import fetch_shared_bibtex, fetch_shared_collection


def test_mkdocs(tmp_path: Path, api) -> None:
    token = api.token("gateway")
    assert fetch_collection_bundle(token, api_base=api.url, cache_dir=tmp_path) == (None, "")
    assert not list(tmp_path.iterdir())


def test_sphinx(tmp_path: Path, api) -> None:
    token = api.token("gateway")
    assert fetch_shared_bibtex(token, api_base=api.url, cache_dir=tmp_path) == ""
    with pytest.raises(ValueError):
        fetch_shared_collection(token, api_base=api.url, cache_dir=tmp_path)
    assert not list(tmp_path.iterdir())
