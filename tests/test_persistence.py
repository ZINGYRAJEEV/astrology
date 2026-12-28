"""Saved charts must stay private to the session that saved them."""

from streamlit.testing.v1 import AppTest


def _app():
    import streamlit as st

    from astro import persistence
    from astro.chart_engine import BirthData

    if st.button("save"):
        persistence.save_chart(BirthData(
            name="Test", year=1990, month=1, day=2, hour=3, minute=4,
            tz_offset=5.5, latitude=28.6, longitude=77.2, place="Delhi",
        ))
    if st.button("delete"):
        for item in persistence.list_charts():
            persistence.delete_chart(item["id"])
    st.write(f"count={len(persistence.list_charts())}")


def _count(at):
    return at.markdown[-1].value


def test_charts_are_private_to_a_session():
    first = AppTest.from_function(_app).run()
    second = AppTest.from_function(_app).run()

    first.button[0].click().run()
    assert _count(first) == "count=1"
    assert _count(second.run()) == "count=0"

    first.button[1].click().run()
    assert _count(first) == "count=0"
