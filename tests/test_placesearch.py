from astro.placesearch import search_places, _norm
import pytz


def test_finds_small_indian_town_with_state_and_timezone():
    res = search_places("Muzaffarpur")
    assert res and res[0].label == "Muzaffarpur, Bihar, India"
    assert res[0].timezone == "Asia/Kolkata"
    pytz.timezone(res[0].timezone)


def test_accent_insensitive():
    assert _norm("Bhāgalpur") == "bhagalpur"
    assert any("Bhagalpur" in p.label or "Bhāgalpur" in p.label for p in search_places("bhagalpur"))


def test_same_name_towns_are_distinguishable():
    labels = [p.label for p in search_places("Aurangabad", limit=12)]
    assert len(labels) == len(set(labels)) and len(labels) >= 2


def test_curated_first_and_short_query_empty():
    assert search_places("Pune")[0].label == "Pune, India"
    assert search_places("a") == []


def test_world_city():
    assert any(p.timezone == "Europe/Paris" for p in search_places("Paris"))
