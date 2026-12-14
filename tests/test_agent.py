
import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from agent.agent import Agent, AgentMaxStepsExceeded
from config.settings import Settings


def make_message(content=None, tool_calls=None):
    """构造模拟的大模型消息。"""

    message = SimpleNamespace(
        role="assistant",
        content=content,
        tool_calls=tool_calls,
    )

    message.model_dump = lambda exclude_none=True: {
        "role": "assistant",
        "content": content,
        **(
            {"tool_calls": tool_calls}
            if tool_calls
            else {}
        ),
    }

    return message


def make_tool_call(
    call_id,
    tool_name,
    arguments,
):
    """构造模拟的 Function Calling 请求。"""

    return {
        "id": call_id,
        "type": "function",
        "function": {
            "name": tool_name,
            "arguments": json.dumps(arguments),
        },
    }


def make_response(message):
    """构造模拟的 LLM Response。"""

    return SimpleNamespace(
        choices=[
            SimpleNamespace(message=message)
        ]
    )


@pytest.fixture
def mock_settings():
    return Settings(
        llm_api_key="test-key",
        llm_base_url="https://example.com/v1",
        llm_model="test-model",
        agent_max_steps=5,
        agent_max_retries=0,
        test_timeout=30,
    )


@pytest.fixture
def mock_executor():
    executor = MagicMock()

    executor.execute_tool_calls.return_value = [
        {
            "tool_call_id": "call_001",
            "role": "tool",
            "name": "query_order",
            "content": json.dumps({
                "tool_name": "query_order",
                "success": True,
                "data": {
                    "order_id": "A001",
                    "order_status": "已发货",
                },
                "error": None,
            }, ensure_ascii=False),
        }
    ]

    return executor


class TestAgent:

    def test_direct_answer_without_tool(
        self,
        mock_settings,
        mock_executor,
    ):
        llm = MagicMock()

        llm.chat.return_value = make_response(
            make_message(
                content="你好，我是电商售后助手。",
            )
        )

        agent = Agent(
            llm_client=llm,
            tool_executor=mock_executor,
            settings=mock_settings,
        )

        result = agent.run("你好")

        assert result["success"] is True
        assert result["answer"] == "你好，我是电商售后助手。"
        assert result["execution_history"] == []
        assert result["total_steps"] == 1

        mock_executor.execute_tool_calls.assert_not_called()

    def test_call_order_tool(
        self,
        mock_settings,
        mock_executor,
    ):
        llm = MagicMock()

        llm.chat.side_effect = [
            make_response(
                make_message(
                    tool_calls=[
                        make_tool_call(
                            "call_001",
                            "query_order",
                            {"order_id": "A001"},
                        )
                    ]
                )
            ),
            make_response(
                make_message(
                    content="订单 A001 已经发货。",
                )
            ),
        ]

        agent = Agent(
            llm_client=llm,
            tool_executor=mock_executor,
            settings=mock_settings,
        )

        result = agent.run("查询订单 A001")

        assert result["success"] is True
        assert result["answer"] == "订单 A001 已经发货。"
        assert len(result["execution_history"]) == 1
        assert result["total_steps"] == 2

        mock_executor.execute_tool_calls.assert_called_once()

        # 第二次请求应当包含工具执行结果
        second_messages = llm.chat.call_args_list[1].kwargs["messages"]

        assert any(
            message["role"] == "tool"
            for message in second_messages
        )

    def test_multiple_tool_calls(
        self,
        mock_settings,
        mock_executor,
    ):
        llm = MagicMock()

        mock_executor.execute_tool_calls.return_value = [
            {
                "tool_call_id": "call_001",
                "role": "tool",
                "name": "query_order",
                "content": '{"success": true}',
            },
            {
                "tool_call_id": "call_002",
                "role": "tool",
                "name": "query_logistics",
                "content": '{"success": true}',
            },
        ]

        llm.chat.side_effect = [
            make_response(
                make_message(
                    tool_calls=[
                        make_tool_call(
                            "call_001",
                            "query_order",
                            {"order_id": "A001"},
                        ),
                        make_tool_call(
                            "call_002",
                            "query_logistics",
                            {"order_id": "A001"},
                        ),
                    ]
                )
            ),
            make_response(
                make_message(
                    content="订单已发货，目前正在运输中。",
                )
            ),
        ]

        agent = Agent(
            llm_client=llm,
            tool_executor=mock_executor,
            settings=mock_settings,
        )

        result = agent.run("查询订单 A001 和物流状态")

        assert result["success"] is True
        assert len(result["execution_history"]) == 2
        assert result["answer"] == "订单已发货，目前正在运输中。"

    def test_max_steps_exceeded(
        self,
        mock_settings,
        mock_executor,
    ):
        mock_settings.agent_max_steps = 2

        llm = MagicMock()

        llm.chat.return_value = make_response(
            make_message(
                tool_calls=[
                    make_tool_call(
                        "call_001",
                        "query_order",
                        {"order_id": "A001"},
                    )
                ]
            )
        )

        agent = Agent(
            llm_client=llm,
            tool_executor=mock_executor,
            settings=mock_settings,
        )

        with pytest.raises(AgentMaxStepsExceeded):
            agent.run("查询订单 A001")

        assert llm.chat.call_count == 2

    def test_empty_user_input(
        self,
        mock_settings,
        mock_executor,
    ):
        llm = MagicMock()

        agent = Agent(
            llm_client=llm,
            tool_executor=mock_executor,
            settings=mock_settings,
        )

        with pytest.raises(ValueError):
            agent.run("")

        llm.chat.assert_not_called()
