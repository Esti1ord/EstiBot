import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from qq_hermes_bridge import admin_memory


def test_admin_and_model_mutations_preserve_each_other(tmp_path):
    def save(index):
        if index % 2:
            admin_memory.add_manual_entry(123, entry_type='memory', text=f'note {index}', weight=1, group_config_dir=tmp_path)
        else:
            assert json.loads(admin_memory.save_group_note(123, f'note {index}', group_config_dir=tmp_path))['status'] == 'saved'
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(save, range(30)))
    entries = admin_memory.list_memory_entries(123, group_config_dir=tmp_path)['entries']
    assert {entry['preview'] for entry in entries} == {f'note {index}' for index in range(30)}


@pytest.mark.parametrize('content', [b'{broken', b'[]', b'{"manual_entries":{}}', b'\xff'])
def test_corrupt_store_is_not_overwritten(tmp_path, content):
    path = tmp_path / '123' / 'manual_memory.json'
    path.parent.mkdir()
    path.write_bytes(content)
    result = json.loads(admin_memory.save_group_note(123, 'new note', group_config_dir=tmp_path))
    assert result == {'status': 'error', 'reason': 'storage_failed'}
    assert path.read_bytes() == content


def test_group_notes_deduplicate_without_rewriting(tmp_path):
    options = {"group_config_dir": tmp_path}
    saved = json.loads(admin_memory.save_group_note(123, "Straße  Club", **options))
    path = tmp_path / "123" / "manual_memory.json"
    before = path.read_bytes()
    duplicate = json.loads(admin_memory.save_group_note(123, " STRASSE\t\nclub ", **options))
    assert duplicate == {"status": "saved", "deduplicated": True, "note_id": saved["note_id"], "note": "Straße Club"}
    assert path.read_bytes() == before


def test_group_note_limit_is_per_group_and_counts_only_memory(tmp_path):
    options = {"group_config_dir": tmp_path}
    admin_memory.add_manual_entry(123, entry_type="prompt_guidance", text="note 0", weight=1, **options)
    disabled = json.loads(admin_memory.save_group_note(123, 'note 0', **options))['note_id']
    admin_memory.delete_or_disable_entry(123, entry_id=disabled, mode='disable', **options)
    for index in range(50):
        saved = json.loads(admin_memory.save_group_note(123, f"note {index}", **options))
        assert saved['status'] == 'saved' and not saved.get('deduplicated')
    assert json.loads(admin_memory.save_group_note(123, 'NOTE 49', **options))['note_id'] == saved['note_id']
    assert json.loads(admin_memory.save_group_note(123, 'another note', **options)) == {
        'status': 'limit_reached', 'message': '本群持久笔记已达上限（50条），请先删除不再需要的旧笔记。'}
    for unsafe in ('123456', 'https://example.com', '[CQ:at,qq=12]', 'password: example'):
        assert json.loads(admin_memory.save_group_note(123, unsafe, **options))['status'] == 'rejected'
    other = json.loads(admin_memory.save_group_note(202, 'note 49', **options))
    assert other['status'] == 'saved' and not other.get('deduplicated')
    admin_memory.delete_group_note(123, saved['note_id'], **options)
    assert json.loads(admin_memory.save_group_note(123, 'another note', **options))['status'] == 'saved'


def test_guidance_is_not_a_deletable_group_note(tmp_path):
    options = {'group_config_dir': tmp_path}
    guidance = admin_memory.add_manual_entry(123, entry_type='prompt_guidance', text='guide', weight=1, **options)
    path = tmp_path / '123' / 'manual_memory.json'
    before = path.read_bytes()
    assert admin_memory.render_group_notes_for_prompt(123, **options) == '- (指导) guide'
    assert json.loads(admin_memory.delete_group_note(123, guidance['entry']['id'], **options)) == {
        'status': 'forbidden', 'reason': 'guidance_protected'}
    assert path.read_bytes() == before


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
