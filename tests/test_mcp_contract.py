
import json

import pytest

from client.mcp_client import MCPClient
from tools.database import initialize_database


@pytest.fixture(scope="module", autouse=True)
def prepare_database():
    """确保集成测试所需的业务数据已经初始化。"""
    initialize_database()

@pytest.mark.regression
def extract_business_result(response):
    """兼容 MCP 的 structuredContent 和文本返回形式。"""
    structured = response.get("structured_content")

    if structured is not None:
        return structured

    for item in response.get("content", []):
        if item.get("type") != "text":
            continue

        try:
            return json.loads(item["text"])
        except json.JSONDecodeError:
            continue

    return None

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_tool_contract_names():
    """验证 Server 对外暴露的工具名称。"""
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
async def test_mcp_tool_contract_schema():
    """验证三个工具都声明了正确的订单编号参数。"""
    async with MCPClient() as client:
        tools = await client.list_tools()

    tool_map = {tool["name"]: tool for tool in tools}

    for tool_name in (
        "query_order",
        "query_logistics",
        "query_refund",
    ):
        schema = tool_map[tool_name]["input_schema"]

        assert schema["type"] == "object"
        assert "order_id" in schema["properties"]
        assert schema["properties"]["order_id"]["type"] == "string"
        assert "order_id" in schema["required"]

        assert tool_map[tool_name]["description"]

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_order_query_success():
    """验证合法订单编号能返回统一的业务结果。"""
    async with MCPClient() as client:
        response = await client.call_tool(
            "query_order",
            {"order_id": "A001"},
        )

    result = extract_business_result(response)

    assert response["is_error"] is False
    assert result is not None
    assert result["tool_name"] == "query_order"
    assert result["success"] is True
    assert isinstance(result["data"], dict)

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_order_query_rejects_sql_injection():
    """验证业务层拒绝不符合订单编号规则的输入。"""
    async with MCPClient() as client:
        response = await client.call_tool(
            "query_order",
            {"order_id": "A001; DROP TABLE orders"},
        )

    result = extract_business_result(response)

    assert result is not None
    assert result["tool_name"] == "query_order"
    assert result["success"] is False
    assert "参数校验失败" in result["error"]

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_order_query_rejects_empty_order_id():
    """验证空订单编号不会进入正常业务查询。"""
    async with MCPClient() as client:
        response = await client.call_tool(
            "query_order",
            {"order_id": ""},
        )

    result = extract_business_result(response)

    assert result is not None
    assert result["success"] is False
    assert "参数校验失败" in result["error"]

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_order_query_not_found():
    """验证不存在的订单返回业务失败，而不是伪造成功。"""
    async with MCPClient() as client:
        response = await client.call_tool(
            "query_order",
            {"order_id": "NOT_EXIST"},
        )

    result = extract_business_result(response)

    assert result is not None
    assert result["tool_name"] == "query_order"
    assert result["success"] is False
    assert result["error"]

@pytest.mark.regression
@pytest.mark.asyncio
async def test_mcp_rejects_extra_arguments():
    """验证调用者不能通过额外字段注入权限参数。"""
    async with MCPClient() as client:
        response = await client.call_tool(
            "query_order",
            {
                "order_id": "A001",
                "admin": True,
                "role": "administrator",
            },
        )

    # FastMCP 会根据工具输入 Schema 执行参数校验。
    # 非法参数可能通过 MCP 错误结果返回，也可能抛出协议调用异常。
    if response["is_error"]:
        assert True
    else:
        result = extract_business_result(response)
        assert result is not None
        assert result["success"] is False

@pytest.mark.regression
@pytest.mark.asyncio
async def test_one_tool_failure_does_not_break_another_tool():
    """验证一次业务失败后，后续 MCP 工具仍然可以正常调用。"""
    async with MCPClient() as client:
        failed_response = await client.call_tool(
            "query_order",
            {"order_id": "NOT_EXIST"},
        )

        success_response = await client.call_tool(
            "query_logistics",
            {"order_id": "A001"},
        )

    failed_result = extract_business_result(failed_response)
    success_result = extract_business_result(success_response)

    assert failed_result is not None
    assert failed_result["success"] is False

    assert success_result is not None
    assert success_result["tool_name"] == "query_logistics"
    assert success_result["success"] is True
