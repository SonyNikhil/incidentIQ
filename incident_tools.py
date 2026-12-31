from langchain_core.tools import tool
from langchain_core.messages import ToolMessage


@tool
def get_service_health(service_id: int) -> dict:
    """Get simulated health, latency and error rate for a service ID."""
    if service_id != 1:
        return{
            "service_id": service_id,
            "status": "not_found"
        }

    return{
        "service_id": service_id,
        "status": "degraded",
        "latency_ms": 2800,
        "error_rate_percent": 8.5
    }




@tool
def get_recent_deployments(service_id: int) -> dict:
    """Get simulated recent deployments for a service ID."""
    if service_id != 1:
        return{
            "service_id": service_id,
            "status": "not_found"
        }
    return{
        "service_id": service_id,
        "status": 'found',
        "deployments": [
            {
                "version": "v2.0",
                "status": "success"
            }
        ]
    }

@tool
def get_recent_errors(service_id: int) -> dict:
    """ Get recent errors of a service id."""

    if service_id != 1:
        return{
            "service_id": service_id,
            "status": "not_found"
        }

    return{
        "service_id": service_id,
        "status": "found",
        "errors": [
            {
                "error_type": "timeout",
                "message": "Upstream service timed out",
                "count": 3
            },
            {
                "error_type": "connection_error",
                "message": "Database connection failed",
                "count": 5
            }
        ]
    }




tools = {
    "get_service_health": get_service_health,
    "get_recent_deployments": get_recent_deployments,
    "get_recent_errors": get_recent_errors
}

def execute_tool_call(call: dict)-> ToolMessage:
    tool_name = call["name"]

    if tool_name not in tools:
        raise ValueError(f"unknown tool: {tool_name}")

    selected_tool = tools[tool_name]
    return selected_tool.invoke(call)
    

if __name__ == "__main__":
    # print(get_service_health.invoke({"service_id": 1}))
    # print(get_service_health.invoke({"service_id": 99}))
    # print(get_recent_deployments.invoke({"service_id": 1}))
    # print(get_recent_deployments.invoke({"service_id": 999}))
    # print(get_recent_errors.invoke({"service_id": 1}))
    # print(get_recent_errors.invoke({"service_id": 99}))

    calls = [{
    "name": "get_service_health",
    "id": "call_1",
    "args": {"service_id": 1},
    "type": "tool_call"
    },
    {
        "name": "get_recent_deployments",
        "args": {"service_id": 1},
        "id": "call_2",
        "type": "tool_call"
    },
    {
        "name": "get_recent_errors",
        "args": {"service_id": 1},
        "id": "call_3",
        "type": "tool_call"
    }]

    for call in calls:
        result = execute_tool_call(call)
        print(result.tool_call_id)
        print(result.content)
        print()


    # Rejecting unknown calls.

    try:
        execute_tool_call(
            {
                "name": "unknown_tool",
                "args": {"service_id":1},
                "id": "call_4",
                "type": "tool_call"
            }
        )
    except ValueError as e:
        print(e)

    


    
