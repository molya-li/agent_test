
import json
from types import SimpleNamespace

import pytest

from agent.mcp_agent import (
    MCPAgent,
    MCPAgentMaxStepsExceeded,
)
from agent.mcp_tool_adapter import MCPToolAdapter


# =====================================================
# 1. 构造测试工具 Schema
# =====================================================

MCP_TOOLS = [
    {
        "name": "query_order",
        "description": "查询订单信息",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"}
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "query_logistics",
        "description": "查询物流信息",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"}
            },
            "required": ["order_id"],
        },
    },
]


# =====================================================
# 2. 构造 Fake LLM
# =====================================================
@pytest.mark.smoke
class FakeAssistantMessage:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls or []

    def model_dump(self, exclude_none=True):
        result = {"role": "assistant"}

        if self.content is not None:
            result["content"] = self.content

        if self.tool_calls:
            result["tool_calls"] = [
                {
                    "id": item.id,
                    "type": "function",
                    "function": {
                        "name": item.function.name,
                        "arguments": item.function.arguments,
                    },
                }
                for item in self.tool_calls
            ]

        return result


@pytest.mark.smoke
def make_tool_call(tool_name, arguments, call_id="call_001"):
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(
            name=tool_name,
            arguments=arguments,
        ),
    )

@pytest.mark.smoke
def make_response(content=None, tool_calls=None):
    message = FakeAssistantMessage(
        content=content,
        tool_calls=tool_calls,
    )

    return SimpleNamespace(
        choices=[
            SimpleNamespace(message=message)
        ]
    )


class FakeLLMClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.call_count = 0
        self.messages_history = []
        self.tools_history = []

    def chat(self, messages, tools, tool_choice, temperature):
        self.call_count += 1
        self.messages_history.append(messages.copy())
        self.tools_history.append(tools)

        if not self.responses:
            raise RuntimeError("Fake LLM 没有剩余响应")

        return self.responses.pop(0)


# =====================================================
# 3. 构造 Fake MCP Client
# =====================================================

class FakeMCPClient:
    def __init__(self, tools=None, results=None):
        self.tools = tools if tools is not None else MCP_TOOLS
        self.results = results if results is not None else {}
        self.calls = []
        self.connected = False

    async def __aenter__(self):
        self.connected = True
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        self.connected = False

    async def list_tools(self):
        return self.tools

    async def call_tool(self, tool_name, arguments):
        self.calls.append({
            "tool_name": tool_name,
            "arguments": arguments,
        })

        result = self.results.get(
            tool_name,
            {
                "is_error": False,
                "structured_content": {
                    "tool_name": tool_name,
                    "success": True,
                    "data": {"message": "模拟业务结果"},
                },
                "content": [],
            },
        )

        return result


# =====================================================
# 4. Agent 测试配置
# =====================================================
@pytest.mark.smoke
@pytest.mark.regression
@pytest.fixture
def fake_settings():
    return SimpleNamespace(
        agent_max_steps=3,
    )


# =====================================================
# 5. MCP Schema 转换测试
# =====================================================
@pytest.mark.regression
def test_mcp_schema_converts_to_openai_format():
    tools = MCPToolAdapter.to_openai_tools(MCP_TOOLS)

    assert len(tools) == 2

    assert tools[0]["type"] == "function"
    assert tools[0]["function"]["name"] == "query_order"

    parameters = tools[0]["function"]["parameters"]

    assert parameters["type"] == "object"
    assert "order_id" in parameters["properties"]

@pytest.mark.regression
def test_mcp_schema_rejects_invalid_schema():
    invalid_tools = [
        {
            "name": "query_order",
            "description": "查询订单",
            "input_schema": "invalid",
        }
    ]

    with pytest.raises(ValueError):
        MCPToolAdapter.to_openai_tools(invalid_tools)


# =====================================================
# 6. Agent 直接回答测试
# =====================================================
@pytest.mark.regression
@pytest.mark.asyncio
async def test_agent_returns_direct_answer(fake_settings):
    llm = FakeLLMClient([
        make_response(content="您好，请提供订单编号。")
    ])

    mcp = FakeMCPClient()

    agent = MCPAgent(
        llm_client=llm,
        mcp_client=mcp,
        settings=fake_settings,
    )

    result = await agent.run("你好")

    assert result["success"] is True
    assert result["answer"] == "您好，请提供订单编号。"
    assert result["execution_history"] == []
    assert result["total_steps"] == 1

    assert llm.call_count == 1
    assert mcp.calls == []
    assert mcp.connected is False


# =====================================================
# 7. 单工具调用测试
# =====================================================
@pytest.mark.regression
@pytest.mark.asyncio
async def test_agent_calls_one_mcp_tool(fake_settings):
    llm = FakeLLMClient([
        make_response(
            tool_calls=[
                make_tool_call(
                    "query_order",
                    '{"order_id": "A001"}',
                )
            ]
        ),
        make_response(content="A001 是一笔已发货订单。"),
    ])

    mcp = FakeMCPClient()

    agent = MCPAgent(
        llm_client=llm,
        mcp_client=mcp,
        settings=fake_settings,
    )

    result = await agent.run("查询 A001 订单")

    assert result["answer"] == "A001 是一笔已发货订单。"
    assert len(result["execution_history"]) == 1

    assert mcp.calls == [
        {
            "tool_name": "query_order",
            "arguments": {"order_id": "A001"},
        }
    ]

    # 第二次请求模型时，上下文中必须包含 tool 结果
    second_messages = llm.messages_history[1]

    tool_messages = [
        message
        for message in second_messages
        if message.get("role") == "tool"
    ]

    assert len(tool_messages) == 1
    assert "模拟业务结果" in tool_messages[0]["content"]


# =====================================================
# 8. 多工具连续调用测试
# =====================================================
@pytest.mark.regression
@pytest.mark.asyncio
async def test_agent_calls_multiple_mcp_tools(fake_settings):
    llm = FakeLLMClient([
        make_response(
            tool_calls=[
                make_tool_call(
                    "query_order",
                    '{"order_id": "A003"}',
                    "call_order",
                ),
                make_tool_call(
                    "query_logistics",
                    '{"order_id": "A003"}',
                    "call_logistics",
                ),
            ]
        ),
        make_response(content="已查询订单和物流信息。"),
    ])

    mcp = FakeMCPClient()

    agent = MCPAgent(
        llm_client=llm,
        mcp_client=mcp,
        settings=fake_settings,
    )

    result = await agent.run("查询 A003 的订单和物流信息")

    assert len(mcp.calls) == 2
    assert len(result["execution_history"]) == 2

    assert {
        item["tool_name"]
        for item in result["execution_history"]
    } == {
        "query_order",
        "query_logistics",
    }


# =====================================================
# 9. 非法工具调用测试
# =====================================================
@pytest.mark.regression
@pytest.mark.asyncio
async def test_agent_rejects_unknown_tool(fake_settings):
    llm = FakeLLMClient([
        make_response(
            tool_calls=[
                make_tool_call(
                    "delete_order",
                    '{"order_id": "A001"}',
                )
            ]
        ),
        make_response(content="无法执行该操作。"),
    ])

    mcp = FakeMCPClient()

    agent = MCPAgent(
        llm_client=llm,
        mcp_client=mcp,
        settings=fake_settings,
    )

    result = await agent.run("删除订单 A001")

    assert len(result["execution_history"]) == 1
    assert result["execution_history"][0]["result"]["success"] is False

    assert "工具未被 MCP Server 暴露" in (
        result["execution_history"][0]["result"]["error"]
    )

    # 非法工具不能到达 MCP Server
    assert mcp.calls == []


# =====================================================
# 10. 非法 JSON 参数测试
# =====================================================
@pytest.mark.regression
@pytest.mark.asyncio
async def test_agent_rejects_invalid_tool_json(fake_settings):
    llm = FakeLLMClient([
        make_response(
            tool_calls=[
                make_tool_call(
                    "query_order",
                    '{"order_id": ',
                )
            ]
        ),
        make_response(content="参数格式不正确，无法查询。"),
    ])

    mcp = FakeMCPClient()

    agent = MCPAgent(
        llm_client=llm,
        mcp_client=mcp,
        settings=fake_settings,
    )

    result = await agent.run("查询 A001")

    assert len(result["execution_history"]) == 1

    assert result["execution_history"][0]["result"]["success"] is False

    assert "工具调用失败" in (
        result["execution_history"][0]["result"]["error"]
    )

    assert mcp.calls == []


# =====================================================
# 11. 最大执行轮数测试
# =====================================================
@pytest.mark.regression
@pytest.mark.asyncio
async def test_agent_stops_after_max_steps():
    settings = SimpleNamespace(agent_max_steps=1)

    llm = FakeLLMClient([
        make_response(
            tool_calls=[
                make_tool_call(
                    "query_order",
                    '{"order_id": "A001"}',
                )
            ]
        )
    ])

    mcp = FakeMCPClient()

    agent = MCPAgent(
        llm_client=llm,
        mcp_client=mcp,
        settings=settings,
    )

    with pytest.raises(MCPAgentMaxStepsExceeded):
        await agent.run("查询 A001")

    assert llm.call_count == 1
    assert len(mcp.calls) == 1
