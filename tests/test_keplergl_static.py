import json

import pandas as pd
import pytest
import streamlit as st
from keplergl import KeplerGl

import streamlit_keplergl
from streamlit_keplergl import keplergl_static


@pytest.fixture
def iframe_calls(monkeypatch):
    """Captures the arguments passed to `st.iframe`."""
    calls = []
    monkeypatch.setattr(
        st,
        "iframe",
        lambda src, **kwargs: calls.append({"html": src, **kwargs}),
        raising=False,
    )
    return calls


@pytest.fixture
def html_calls(monkeypatch):
    """Captures `st.components.v1.html` calls, with `st.iframe` unavailable."""
    monkeypatch.delattr(st, "iframe", raising=False)
    calls = []
    monkeypatch.setattr(
        streamlit_keplergl.components,
        "html",
        lambda html, **kwargs: calls.append({"html": html, **kwargs}),
    )
    return calls


def test_renders_map_with_figure_height(iframe_calls):
    keplergl_static(KeplerGl(height=400))

    assert len(iframe_calls) == 1
    call = iframe_calls[0]
    assert call["height"] == 410
    assert call["width"] == "stretch"


def test_renders_data_into_html(iframe_calls, capsys):
    df = pd.DataFrame({"City": ["Lyon"], "Latitude": [45.76], "Longitude": [4.84]})
    keplergl_static(KeplerGl(height=400, data={"cities": df}))

    html = iframe_calls[0]["html"]
    assert isinstance(html, str)
    assert "keplergl.min.js" in html
    assert "Lyon" in html
    # keplergl's "Map saved to ...!" message is not printed.
    assert capsys.readouterr().out == ""


def test_blob_loader_embeds_page_without_closing_script_early():
    page = '<html><script>var s = "</script>";</script>ü</html>'
    loader = streamlit_keplergl._blob_loader(page)

    assert loader.count("</script>") == 1
    embedded = loader.split("new Blob([", 1)[1].rsplit("], {type", 1)[0]
    assert json.loads(embedded) == page


def test_explicit_height_and_width_override_figure(iframe_calls):
    keplergl_static(KeplerGl(height=400), height=600, width=800)

    assert iframe_calls[0]["height"] == 610
    assert iframe_calls[0]["width"] == 800


def test_falls_back_to_components_html_without_st_iframe(html_calls):
    """Older streamlit versions have no `st.iframe`."""
    keplergl_static(KeplerGl(height=400), width=800)

    assert len(html_calls) == 1
    assert html_calls[0]["height"] == 410
    assert html_calls[0]["width"] == 800


def test_passes_center_map_and_read_only_to_keplergl(iframe_calls, monkeypatch):
    """Guards against a signature change in the keplergl `save_to_html` API."""
    fig = KeplerGl(height=400)
    received = {}
    original = fig.save_to_html

    def spy(**kwargs):
        received.update(kwargs)
        return original(**kwargs)

    monkeypatch.setattr(fig, "save_to_html", spy)
    keplergl_static(fig, center_map=True, read_only=True)

    assert received["center_map"] is True
    assert received["read_only"] is True


@pytest.mark.parametrize("fig", ["not a map", None, 42])
def test_raises_on_non_keplergl_figure(fig, iframe_calls):
    with pytest.raises(TypeError, match="keplergl.KeplerGl"):
        keplergl_static(fig)

    assert iframe_calls == []
