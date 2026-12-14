from __future__ import annotations

import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from configurator import SystemConfigurator


class Application:
    def run(self) -> None:
        st.set_page_config(
            page_title="Система управления отелем",
            page_icon="🏨",
            layout="centered",
        )
        if "manager" not in st.session_state:
            st.session_state["manager"] = SystemConfigurator().build_system()
        st.session_state["manager"].render()


if __name__ == "__main__":
    Application().run()
