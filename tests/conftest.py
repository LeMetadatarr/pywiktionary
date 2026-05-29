import os

import pytest

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "live: hits the live Wiktionary API (network required)")


@pytest.fixture
def water_wikitext() -> str:
    with open(os.path.join(FIXTURES, "water.wikitext"), encoding="utf-8") as fh:
        return fh.read()
