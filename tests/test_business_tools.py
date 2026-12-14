
import sqlite3

import pytest

from tools import order_tools
from tools import logistics_tools
from tools import refund_tools

from tools.database import initialize_database
from tools.schemas import (
    OrderQueryInput,
    LogisticsQueryInput,
    RefundQueryInput,
)


@pytest.fixture
def test_database(tmp_path, monkeypatch):
    """为每个测试准备独立数据库。"""

    database_path = tmp_path / "test_agent.db"

    def get_test_connection():
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        return connection

    monkeypatch.setattr(
        "tools.database.get_connection",
        get_test_connection,
    )

    monkeypatch.setattr(
        order_tools,
        "get_connection",
        get_test_connection,
    )

    monkeypatch.setattr(
        logistics_tools,
        "get_connection",
        get_test_connection,
    )

    monkeypatch.setattr(
        refund_tools,
        "get_connection",
        get_test_connection,
    )

    initialize_database()

    return database_path


class TestOrderTool:

    def test_query_existing_order(self, test_database):

        result = order_tools.query_order(
            OrderQueryInput(order_id="A001")
        )

        assert result.success is True
        assert result.tool_name == "query_order"
        assert result.data["order_id"] == "A001"
        assert result.data["product_name"] == "无线蓝牙耳机"

    def test_query_nonexistent_order(self, test_database):

        result = order_tools.query_order(
            OrderQueryInput(order_id="A999")
        )

        assert result.success is False
        assert "订单不存在" in result.error


class TestLogisticsTool:

    def test_query_existing_logistics(self, test_database):

        result = logistics_tools.query_logistics(
            LogisticsQueryInput(order_id="A001")
        )

        assert result.success is True
        assert result.data["company"] == "顺丰速运"
        assert result.data["tracking_no"] == "SF100001"

    def test_query_nonexistent_logistics(self, test_database):

        result = logistics_tools.query_logistics(
            LogisticsQueryInput(order_id="A999")
        )

        assert result.success is False
        assert "没有找到" in result.error


class TestRefundTool:

    def test_query_existing_refund(self, test_database):

        result = refund_tools.query_refund(
            RefundQueryInput(order_id="A003")
        )

        assert result.success is True
        assert result.data["refund_amount"] == 99.0
        assert result.data["refund_status"] == "处理中"

    def test_query_nonexistent_refund(self, test_database):

        result = refund_tools.query_refund(
            RefundQueryInput(order_id="A001")
        )

        assert result.success is False
        assert "没有找到" in result.error


class TestToolResult:

    def test_tool_result_has_standard_structure(self, test_database):

        result = order_tools.query_order(
            OrderQueryInput(order_id="A001")
        )

        result_dict = result.model_dump()

        assert set(result_dict.keys()) == {
            "tool_name",
            "success",
            "data",
            "error",
        }
