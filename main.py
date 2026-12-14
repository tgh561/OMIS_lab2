"""Точка входа: «main» Приложение."""
from __future__ import annotations

import streamlit as st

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
