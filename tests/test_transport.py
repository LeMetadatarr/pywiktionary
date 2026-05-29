import pytest

from pywiktionary.transport import Transport, default_transport


def test_invalid_mode_rejected():
    with pytest.raises(ValueError):
        Transport(mode="telepathy")


def test_modes_accepted():
    for m in ("requests", "curl_cffi", "wayback", "flaresolverr"):
        assert Transport(mode=m).mode == m


def test_default_transport_is_shared():
    assert default_transport() is default_transport()


def test_env_prefix_isolated():
    t = Transport()
    # the session carries our env prefix so PYWIKTIONARY_* vars apply
    assert t.session.env_prefix == "PYWIKTIONARY"
