import pytest

import database


@pytest.fixture(autouse=True)
def temp_database(tmp_path, monkeypatch):
    """Every test gets its own empty database file."""
    monkeypatch.setenv("SETU_DB_PATH", str(tmp_path / "test.db"))
    database.init_db()


def test_saved_translation_appears_in_history():
    new_id = database.save_translation("en", "hi", "natural", "Hello", "हैलो")
    history = database.get_history()
    assert history[0]["id"] == new_id
    assert history[0]["source_text"] == "Hello"
    assert history[0]["translated_text"] == "हैलो"


def test_history_is_newest_first_and_respects_limit():
    for number in range(5):
        database.save_translation("en", "hi", "natural", f"text {number}", "x")
    history = database.get_history(limit=3)
    assert [item["source_text"] for item in history] == ["text 4", "text 3", "text 2"]


def test_delete_history_removes_everything():
    database.save_translation("en", "hi", "natural", "a", "b")
    database.save_translation("en", "hi", "natural", "c", "d")
    assert database.delete_history() == 2
    assert database.get_history() == []


def test_delete_history_keeps_feedback_but_unlinks_it():
    translation_id = database.save_translation("en", "hi", "natural", "a", "b")
    database.save_feedback(4, "ok", "en", "hi", "natural", translation_id)
    database.delete_history()
    assert database.count_feedback() == 1


def test_feedback_is_saved():
    assert database.save_feedback(5, None, "en", "gu", "literal") >= 1
    assert database.count_feedback() == 1


def test_sql_injection_text_is_stored_as_plain_text():
    evil = "'; DROP TABLE translations; --"
    database.save_translation("en", "hi", "natural", evil, "x")
    history = database.get_history()  # the table still exists
    assert history[0]["source_text"] == evil


def test_html_text_is_stored_unchanged():
    payload = "<script>alert(1)</script>"
    database.save_translation("en", "hi", "natural", payload, "x")
    assert database.get_history()[0]["source_text"] == payload


def test_broken_database_path_raises_database_error(monkeypatch):
    monkeypatch.setenv("SETU_DB_PATH", "/this/folder/does/not/exist/test.db")
    with pytest.raises(database.DatabaseError):
        database.save_translation("en", "hi", "natural", "a", "b")