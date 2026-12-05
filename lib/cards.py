"""Give every bordered container a CSS class, so it can be styled as a white card.

Streamlit 1.68 adds no marker to bordered containers. `install()` wraps `container()` so that `st.container(border=True)`
(and `col.container(border=True)`) gets a key `card_<n>`, which Streamlit turns into the class `st-key-card_<n>`.
Call `reset()` at the start of every run so the keys are the same on every rerun.
"""
import streamlit as st
from streamlit.delta_generator import DeltaGenerator

_COUNTER = "_bkk_card_n"


def reset():
    st.session_state[_COUNTER] = 0


def install():
    if getattr(DeltaGenerator, "_bkk_cards", False):
        return
    original = DeltaGenerator.container

    def container(self, *, border=None, key=None, **kwargs):
        if border and key is None:
            st.session_state[_COUNTER] = st.session_state.get(_COUNTER, 0) + 1
            key = f"card_{st.session_state[_COUNTER]}"
        return original(self, border=border, key=key, **kwargs)

    DeltaGenerator.container = container
    DeltaGenerator._bkk_cards = True
    st.container = container.__get__(st._main)       # st.container was bound before the patch
