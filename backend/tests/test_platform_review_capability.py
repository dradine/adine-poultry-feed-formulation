import asyncio

import pytest

from adineh import database


@pytest.mark.parametrize("rpc_result,expected", [(True, True), (False, False)])
def test_platform_source_reviewer_capability_uses_service_role_rpc(monkeypatch, rpc_result, expected):
    calls = {}

    async def fake_rpc(function_name, payload):
        calls["function_name"] = function_name
        calls["payload"] = payload
        return rpc_result

    monkeypatch.setattr(database, "_rpc", fake_rpc)
    result = asyncio.run(database.is_platform_source_reviewer("11111111-1111-4111-8111-111111111111"))

    assert result is expected
    assert calls["function_name"] == "adineh_is_platform_source_reviewer"
    assert calls["payload"] == {"p_actor_user_id": "11111111-1111-4111-8111-111111111111"}
