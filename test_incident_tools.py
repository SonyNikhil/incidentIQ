import json
import pytest

from incident_tools import execute_tool_call


def test_deployment_tool_routing():

    call={
        "name": "get_recent_deployments",
        "args": {"service_id":1},
        "id": "call_1",
        "type": "tool_call"
    }

    result = execute_tool_call(call)
    payload = json.loads(result.content)

    assert result.tool_call_id == "call_1"
    assert payload["service_id"] ==1
    assert payload["deployments"][0]["version"] =="v2.0"


def test_error_tool_routing():
    call = {
        "name": "get_recent_errors",
        "args": {"service_id": 1},
        "id": "call_2",
        "type": "tool_call"
    }

    result = execute_tool_call(call)
    payload = json.loads(result.content)

    assert result.tool_call_id == "call_2"
    assert payload["service_id"] == 1
    assert len(payload["errors"]) == 2
    assert payload["errors"][0]["error_type"] == "timeout"
    assert payload["errors"][1]["error_type"] == "connection_error"


def test_unknown_tool_rejected():
    call = {
        "name": "unknown_tool",
        "args": {"service_id": 1},
        "id": "call_3",
        "type": "tool_call"
    }

    with pytest.raises(ValueError):
        execute_tool_call(call)