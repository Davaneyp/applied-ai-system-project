"""Smoke tests for the Streamlit UI using Streamlit's AppTest (no API calls)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_loads():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert at.title[0].value == "🐾 PawPal AI"


def test_example_fills_the_request_box():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.selectbox[0].select("Dog with hip problems").run()
    assert "Max" in at.text_area[0].value


def test_emergency_shows_vet_message():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_area[0].input("My dog ate chocolate").run()
    at.button[0].click().run()
    assert not at.exception
    assert "veterinarian" in at.error[0].value


def test_empty_request_shows_warning():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button[0].click().run()
    assert "describe your pets" in at.warning[0].value
