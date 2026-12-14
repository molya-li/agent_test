
import json
import sqlite3
from unittest.mock import patch

import pytest

from tools.database import initialize_database
from tools.schemas import OrderQueryInput
from tools.tool_executor import ToolExecutor


@pytest.fixture
def executor():
    return ToolExecutor()


@pytest.fixture
def test_database(tmp_path, monkeypatch):
    """为执行引擎测试创建独立数据库。"""

    database_path = tmp_path / "executor_test.db"

    def get_test_connection():
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        return connection

    monkeypatch.setattr(
        "tools.database.get_connection",
        get_test_connection,
    )

    monkeypatch.setattr(
        "tools.order_tools.get_connection",
        get_test_connection,
    )

    monkeypatch.setattr(
        "tools.logistics_tools.get_connection",
        get_test_connection,
    )

    monkeypatch.setattr(
        "tools.refund_tools.get_connection",
        get_test_connection,
    )

    initialize_database()

    return database_path


class TestToolExecutor:

    def test_execute_order_tool(self, executor, test_database):

        tool_call = {
            "id": "call_001",
            "function": {
                "name": "query_order",
                "arguments": json.dumps({
                    "order_id": "A001"
                }),
            },
        }

        result = executor.execute_tool_call(tool_call)
        content = json.loads(result["content"])

        assert result["tool_call_id"] == "call_001"
        assert result["role"] == "tool"
        assert result["name"] == "query_order"
        assert content["success"] is True
        assert content["data"]["order_id"] == "A001"

    def test_unknown_tool(self, executor):

        tool_call = {
            "id": "call_002",
            "function": {
                "name": "query_unknown",
                "arguments": "{}",
            },
        }

        result = executor.execute_tool_call(tool_call)
        content = json.loads(result["content"])

        assert content["success"] is False
        assert "未注册的工具" in content["error"]

    def test_invalid_json_arguments(self, executor):

        tool_call = {
            "id": "call_003",
            "function": {
                "name": "query_order",
                "arguments": "{invalid json}",
            },
        }

        result = executor.execute_tool_call(tool_call)
        content = json.loads(result["content"])

        assert content["success"] is False
        assert "合法的 JSON" in content["error"]

    def test_missing_required_argument(self, executor):

        tool_call = {
            "id": "call_004",
            "function": {
                "name": "query_order",
                "arguments": "{}",
            },
        }

        result = executor.execute_tool_call(tool_call)
        content = json.loads(result["content"])

        assert content["success"] is False
        assert "参数校验失败" in content["error"]

    def test_extra_argument_rejected(self, executor):

        tool_call = {
            "id": "call_005",
            "function": {
                "name": "query_order",
                "arguments": json.dumps({
                    "order_id": "A001",
                    "password": "123456",
                }),
            },
        }

        result = executor.execute_tool_call(tool_call)
        content = json.loads(result["content"])

        assert content["success"] is False
        assert "参数校验失败" in content["error"]

    def test_business_exception_handled(self, executor):

        with patch(
            "tools.tool_executor.get_tool_info"
        ) as mock_get_tool_info:

            mock_get_tool_info.return_value = {
                "input_model": OrderQueryInput,
                "handler": lambda params: 1 / 0,
            }

            tool_call = {
                "id": "call_006",
                "function": {
                    "name": "query_order",
                    "arguments": '{"order_id": "A001"}',
                },
            }

            result = executor.execute_tool_call(tool_call)
            content = json.loads(result["content"])

            assert content["success"] is False
            assert "工具执行异常" in content["error"]

    def test_execute_multiple_tool_calls(
        self,
        executor,
        test_database,
    ):

        tool_calls = [
            {
                "id": "call_007",
                "function": {
                    "name": "query_order",
                    "arguments": '{"order_id": "A001"}',
                },
            },
            {
                "id": "call_008",
                "function": {
                    "name": "query_logistics",
                    "arguments": '{"order_id": "A001"}',
                },
            },
        ]

        results = executor.execute_tool_calls(tool_calls)

        assert len(results) == 2

        assert results[0]["name"] == "query_order"
        assert results[1]["name"] == "query_logistics"

        assert all(
            json.loads(item["content"])["success"]
            for item in results
        )
