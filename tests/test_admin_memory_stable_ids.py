import json

from qq_hermes_bridge import admin_memory


def test_legacy_copied_id_survives_delete_strengthen_and_reload(tmp_path):
    path = tmp_path / "123" / "manual_memory.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({
        "version": 1,
        "group_id": 123,
        "manual_entries": [
            {"ts": 1000, "text": "first invented entry"},
            {"ts": 1001, "text": "second invented entry"},
            {"id": "manual:existing", "ts": 1002, "text": "existing entry"},
        ],
    }))
    options = {"group_config_dir": tmp_path}
    entries = admin_memory.list_memory_entries(123, **options)["entries"]
    selected = {e["preview"]: e["id"] for e in entries}
    before = path.read_bytes()
    assert admin_memory.list_memory_entries(123, **options)["entries"] == entries
    assert path.read_bytes() == before  # Listing does not write a migration.
    admin_memory.delete_or_disable_entry(123, entry_id=selected["first invented entry"], mode="delete", **options)
    result = admin_memory.strengthen_entry(123, entry_id=selected["second invented entry"], amount=1, **options)
    assert result["entry"]["id"] == selected["second invented entry"]
    assert {e["id"] for e in admin_memory.list_memory_entries(123, **options)["entries"]} == {
        selected["second invented entry"], selected["existing entry"],
    }
    stored = json.loads(path.read_text())["manual_entries"]
    assert all(item.get("id") for item in stored)
    assert stored[-1]["id"].endswith(":existing")
    assert admin_memory.list_memory_entries(202, **options)["entries"] == []
