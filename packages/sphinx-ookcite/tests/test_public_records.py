"""Publication dates of shared records survive static export."""

import json

import pytest

from sphinx_ookcite.client import parse_shared_payload


@pytest.mark.parametrize(
    "published",
    [{"date": {"year": 2026, "month": 6}}, {"issued": {"date-parts": [[2026, 6, 4]]}}],
)
def test_shared_metadata(published):
    record = {
        "title": "Two-dimensional RMSD projections for reaction path visualization and validation",
        "authors": [{"given": "Rohit", "family": "Goswami"}],
        "doi": "10.1016/j.mex.2026.103851",
        "citation_key": "goswami2026",
        **published,
    }
    collection = parse_shared_payload("SampleTok123", {"entries": [{"metadata": record}]})
    assert collection.entries[0].year == 2026
    assert "year = {2026}" in collection.to_bibtex()
    article, = json.loads(collection.to_csl_json())
    assert article["issued"] == {"date-parts": [[2026]]}
    assert article["DOI"] == record["doi"]
