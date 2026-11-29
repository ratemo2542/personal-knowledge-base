from knowledge_base.store import KnowledgeStore


def test_add_get_tags_and_search(tmp_path):
    store = KnowledgeStore(tmp_path / "notes.db")
    note_id = store.add("Trading plan", "Wait for premium and confirmation.", tags=["Trading"])
    note = store.get(note_id)
    assert note is not None
    assert note["tags"] == ["trading"]
    assert store.search("premium")[0]["id"] == note_id


def test_delete_removes_note_and_search_result(tmp_path):
    store = KnowledgeStore(tmp_path / "notes.db")
    note_id = store.add("Project idea", "Build a private searchable library.")
    assert store.delete(note_id)
    assert store.get(note_id) is None
    assert store.search("searchable") == []


def test_validation(tmp_path):
    store = KnowledgeStore(tmp_path / "notes.db")
    try:
        store.add("", "content")
        assert False, "Expected ValueError"
    except ValueError:
        pass
    try:
        store.search(" ")
        assert False, "Expected ValueError"
    except ValueError:
        pass
