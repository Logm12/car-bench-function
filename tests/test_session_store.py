from src.agent.session_store import SQLiteSessionStore


def test_sqlite_session_store_crud_and_payloads(tmp_path):
    store = SQLiteSessionStore(str(tmp_path / "sessions.sqlite"))

    session = store.create_session("driver-a", title="Bat dieu hoa 24 do")
    assert session["driver_id"] == "driver-a"
    assert session["title"] == "Bat dieu hoa 24 do"

    store.append_message(session["id"], "user", "Bat dieu hoa 24 do")
    store.append_message(session["id"], "assistant", "Da bat dieu hoa.", "completed")
    store.append_tool_event(
        session["id"],
        "vehicle_control",
        "called",
        {"system": "climate", "device": "temp", "value": 24},
    )
    store.save_snapshot(
        session["id"],
        "completed",
        "CALL_TOOLS",
        ["vehicle_control"],
        {"decision": "CALL_TOOLS"},
        {"status": "completed", "message": "Da bat dieu hoa."},
        thread_id=session["thread_id"],
    )

    loaded = store.get_session(session["id"])
    assert loaded["messages"][0]["role"] == "user"
    assert loaded["tool_events"][0]["name"] == "vehicle_control"
    assert loaded["agent_snapshot"]["selected_tools"] == ["vehicle_control"]

    renamed = store.rename_session(session["id"], "Dieu hoa")
    assert renamed["title"] == "Dieu hoa"
    assert len(store.list_sessions("driver-a")) == 1

    assert store.delete_session(session["id"])
    assert store.list_sessions("driver-a") == []
