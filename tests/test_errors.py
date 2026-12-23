"""The errors of a failed request or reply. Offline."""
import copy
import json
import logging
import pickle

import pytest
import requests

import pywiktionary as wikt
from pywiktionary import Transport, id_from_url
from pywiktionary.models import LanguageEntry


def reply(status=200, body=b"{}", content_type="application/json", **headers):
    r = requests.Response()
    r.status_code, r._content = status, body
    r.headers.update({"Content-Type": content_type, **headers})
    r.url = "https://en.wiktionary.org/w/api.php"
    return r


def api(**data):
    return reply(body=json.dumps(data).encode())


class Session:
    """Answers each ``get`` with the next reply, or raises it."""

    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def get(self, url, params=None, timeout=None):
        self.calls.append(params)
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer


def transport(*answers):
    t = Transport(mode="requests")
    t._session = Session(*answers)
    return t


def page(wikitext):
    return api(parse={"wikitext": wikitext})


CALLS = [
    lambda t: wikt.get_word("water", transport=t),
    lambda t: wikt.get_page("water", transport=t),
    lambda t: wikt.search("water", transport=t),
    lambda t: wikt.random_words(transport=t),
]


@pytest.mark.parametrize("call", CALLS)
@pytest.mark.parametrize("code", ["ratelimited", "maxlag", "readonly", "internal_api_error_X"])
def test_an_api_error_raises(call, code):
    with pytest.raises(wikt.Unavailable, match=code):
        call(transport(api(error={"code": code})))


@pytest.mark.parametrize("code", ["missingtitle", "invalidtitle"])
def test_a_page_that_does_not_exist_is_none(code):
    assert wikt.get_word("x", transport=transport(api(error={"code": code}))) is None
    assert wikt.get_page("x", transport=transport(api(error={"code": code}))) is None


@pytest.mark.parametrize("value", [None, "", "  "])
def test_a_blank_argument_gives_nothing_without_a_request(value):
    t = transport()
    assert wikt.get_word(value, transport=t) is None
    assert wikt.get_page(value, transport=t) is None
    assert wikt.search(value, transport=t) == []


def test_a_number_is_a_title():
    t = transport(api(error={"code": "missingtitle"}))
    assert wikt.get_page(5, transport=t) is None
    assert t.session.calls[0]["page"] == 5


def test_an_argument_that_the_api_refuses_is_a_value_error():
    with pytest.raises(ValueError, match="badinteger"):
        wikt.search("x", limit="many", transport=transport(api(error={"code": "badinteger"})))


@pytest.mark.parametrize("status, content_type, body, expected", [
    (429, "text/html", b"slow down", wikt.Unavailable),
    (500, "text/html", b"oops", wikt.Unavailable),
    (403, "text/html", b"<html>blocked", wikt.Unavailable),
    (403, "application/json", b"{}", wikt.AccessDenied),
    (401, "application/json", b"{}", wikt.AccessDenied),
    (404, "text/html", b"<html>gone", wikt.Unavailable),
    (404, "application/json", b"{}", wikt.NotFound),
])
def test_an_http_status(status, content_type, body, expected):
    with pytest.raises(requests.HTTPError) as caught:  # what a caller caught before
        wikt.get_word("water", transport=transport(reply(status, body, content_type)))
    error = caught.value
    assert isinstance(error, expected) and error.status == status
    assert error.response.status_code == status
    for twin in (pickle.loads(pickle.dumps(error)), copy.copy(error), copy.deepcopy(error)):
        assert isinstance(twin, expected) and isinstance(twin, requests.HTTPError)
        assert (str(twin), twin.status) == (str(error), status) and "water" in str(twin)


def test_retry_after():
    with pytest.raises(wikt.Unavailable) as caught:
        wikt.search("x", transport=transport(reply(429, **{"Retry-After": "7"})))
    assert caught.value.retry_after == 7.0


@pytest.mark.parametrize("cause", [
    requests.ConnectionError("refused"), requests.Timeout("slow"),
    requests.TooManyRedirects("loop"), RuntimeError("bot challenge served"),
    ConnectionResetError(104, "reset"),
])
def test_a_transport_error_keeps_its_class(cause):
    with pytest.raises(type(cause)) as caught:
        wikt.get_word("water", transport=transport(cause))
    error = caught.value
    assert isinstance(error, wikt.Unavailable) and error.__cause__ is cause
    assert error.status is None
    # a builtin OSError keeps its own text; the others name the page
    assert ("water" in str(error)) == (getattr(cause, "errno", None) is None)
    assert str(cause) in str(error)
    twin = pickle.loads(pickle.dumps(error))
    assert isinstance(twin, type(cause)) and isinstance(twin, wikt.Unavailable)
    assert getattr(twin, "errno", None) == getattr(cause, "errno", None)


def test_a_wrong_url_is_not_unavailable():
    with pytest.raises(requests.exceptions.InvalidURL) as caught:
        wikt.search("x", transport=transport(requests.exceptions.InvalidURL("bad")))
    assert not isinstance(caught.value, wikt.WiktionaryError)


@pytest.mark.parametrize("body", [b"<html>", b"[1]", b"{}", b"[" * 100000, b"1" * 5000])
@pytest.mark.parametrize("call", CALLS)
def test_an_unreadable_reply(call, body):
    with pytest.raises(wikt.UnreadableReply):
        call(transport(reply(body=body)))


def test_not_json_is_still_a_json_error():
    with pytest.raises(requests.JSONDecodeError) as caught:
        wikt.search("x", transport=transport(reply(body=b"<html>")))
    twin = pickle.loads(pickle.dumps(caught.value))
    assert isinstance(twin, wikt.UnreadableReply) and twin.pos == caught.value.pos


@pytest.mark.parametrize("url_title", ["água", "вода", "ice cream", "C#"])
def test_id_from_url_inverts_the_url(url_title):
    url = LanguageEntry(title=url_title, language="Old English").url
    assert id_from_url(url) == f"{url_title}#Old English"


TWO = """==Spanish==
===Etymology 1===
====Pronunciation====
{{es-pr|a}}
===Etymology 2===
====Pronunciation====
{{es-pr|b}}
"""


def expanded(ipa):
    return api(expandtemplates={"wikitext": f'<span class="IPA">{ipa}</span>'})


def test_every_pronunciation_section_is_expanded():
    t = transport(page(TWO), expanded("/a/"), expanded("/b/"))
    assert wikt.get_word("x", "Spanish", transport=t).ipa == ["/a/", "/b/"]
    assert [c["text"].strip() for c in t.session.calls[1:]] == ["{{es-pr|a}}", "{{es-pr|b}}"]


def test_literal_ipa_stays_first():
    text = TWO.replace("{{es-pr|a}}", "{{IPA|es|/lit/}}")
    t = transport(page(text), expanded("/b/"))
    assert wikt.get_word("x", "Spanish", transport=t).ipa == ["/lit/", "/b/"]


def test_a_section_that_cannot_be_expanded_does_not_cost_the_entry(caplog):
    t = transport(page(TWO), api(error={"code": "ratelimited"}), expanded("/b/"))
    with caplog.at_level(logging.WARNING):
        assert wikt.get_word("x", "Spanish", transport=t).ipa == ["/b/"]
    assert "no template IPA" in caplog.text
