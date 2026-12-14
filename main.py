"""Точка входа: «main» Приложение."""
from __future__ import annotations

import os
import sys

import streamlit as st

# Позволяет запускать `streamlit run hotel_app/main.py` из любой директории.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from configurator import КонфигураторСистемы


class Приложение:
    def запустить(self) -> None:
        st.set_page_config(
            page_title="Система управления отелем",
            page_icon="🏨",
            layout="centered",
        )
        if "менеджер" not in st.session_state:
            st.session_state["менеджер"] = КонфигураторСистемы().собратьСистему()
        st.session_state["менеджер"].отрисовать()


if __name__ == "__main__":
    Приложение().запустить()
