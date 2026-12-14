
import pytest
from pydantic import ValidationError

from tools.schemas import (
    OrderQueryInput,
    LogisticsQueryInput,
    RefundQueryInput,
    ToolResult,
)
from tools.tool_registry import (
    TOOL_REGISTRY,
    get_tool_definitions,
    get_tool_input_model,
    validate_tool_arguments,
)


class TestToolInputSchemas:

    def test_valid_order_input(self):
        result = OrderQueryInput(order_id="A001")

        assert result.order_id == "A001"

    def test_valid_logistics_input(self):
        result = LogisticsQueryInput(order_id="A002")

        assert result.order_id == "A002"

    def test_valid_refund_input(self):
        result = RefundQueryInput(order_id="A003")

        assert result.order_id == "A003"

    def test_missing_order_id(self):
        with pytest.raises(ValidationError):
            OrderQueryInput()

    def test_empty_order_id(self):
        with pytest.raises(ValidationError):
            OrderQueryInput(order_id="")

    def test_invalid_order_id_format(self):
        with pytest.raises(ValidationError):
            OrderQueryInput(order_id="A001@#")

    def test_extra_parameter_rejected(self):
        with pytest.raises(ValidationError):
            OrderQueryInput(
                order_id="A001",
                password="123456",
            )

    def test_order_id_too_long(self):
        with pytest.raises(ValidationError):
            OrderQueryInput(order_id="A" * 33)


class TestToolRegistry:

    def test_all_tools_registered(self):
        assert "query_order" in TOOL_REGISTRY
        assert "query_logistics" in TOOL_REGISTRY
        assert "query_refund" in TOOL_REGISTRY

    def test_get_tool_input_model(self):
        model = get_tool_input_model("query_order")

        assert model == OrderQueryInput

    def test_unknown_tool_rejected(self):
        with pytest.raises(ValueError):
            get_tool_input_model("query_unknown")

    def test_validate_tool_arguments(self):
        result = validate_tool_arguments(
            "query_order",
            {"order_id": "A001"},
        )

        assert isinstance(result, OrderQueryInput)
        assert result.order_id == "A001"

    def test_invalid_tool_arguments_rejected(self):
        with pytest.raises(ValidationError):
            validate_tool_arguments(
                "query_order",
                {"order_id": ""},
            )

    def test_generate_function_calling_schema(self):
        definitions = get_tool_definitions()

        assert len(definitions) == 3

        tool_names = [
            item["function"]["name"]
            for item in definitions
        ]

        assert "query_order" in tool_names
        assert "query_logistics" in tool_names
        assert "query_refund" in tool_names

    def test_function_schema_structure(self):
        definitions = get_tool_definitions()

        for item in definitions:
            assert item["type"] == "function"

            function = item["function"]

            assert function["name"]
            assert function["description"]

            parameters = function["parameters"]

            assert parameters["type"] == "object"
            assert "order_id" in parameters["properties"]
            assert "order_id" in parameters["required"]
            assert parameters["additionalProperties"] is False

    def test_tool_result_serialization(self):
        result = ToolResult(
            tool_name="query_order",
            success=True,
            data={"order_id": "A001"},
        )

        data = result.model_dump()

        assert data["tool_name"] == "query_order"
        assert data["success"] is True
        assert data["data"]["order_id"] == "A001"
        assert data["error"] is None
