
import json

import pytest

from client.mcp_client import MCPClient

@pytest.mark.regression
def extract_result(response):
    """兼容 MCP structuredContent 和 TextContent 两种结果形式。"""
    structured = response.get("structured_content")

    if structured is not None:
        return structured

    for item in response.get("content", []):
        if item.get("type") == "text":
            try:
                return json.loads(item["text"])
            except json.JSONDecodeError:
                pass

    return None

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_server_discovers_three_tools():
    async with MCPClient() as client:
        tools = await client.list_tools()

    tool_names = {tool["name"] for tool in tools}

    assert tool_names == {
        "query_order",
        "query_logistics",
        "query_refund",
    }

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_client_queries_order():
    async with MCPClient() as client:
        response = await client.call_tool(
            "query_order",
            {"order_id": "A001"},
        )

    result = extract_result(response)

    assert response["is_error"] is False
    assert result is not None
    assert result["success"] is True
    assert result["tool_name"] == "query_order"

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_client_rejects_invalid_order_id():
    async with MCPClient() as client:
        response = await client.call_tool(
            "query_order",
            {"order_id": "A001; DROP TABLE orders"},
        )

    result = extract_result(response)

    assert result is not None
    assert result["success"] is False
    assert "参数校验失败" in result["error"]

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_client_returns_business_not_found():
    async with MCPClient() as client:
        response = await client.call_tool(
            "query_order",
            {"order_id": "NOT_EXIST"},
        )

    result = extract_result(response)

    assert result is not None
    assert result["success"] is False

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_client_rejects_call_before_connection():
    client = MCPClient()

    with pytest.raises(Exception, match="尚未建立连接"):
        await client.list_tools()
