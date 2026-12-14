
from tools.schemas import (
    OrderQueryInput,
    LogisticsQueryInput,
    RefundQueryInput,
)

from tools.order_tools import query_order
from tools.logistics_tools import query_logistics
from tools.refund_tools import query_refund


TOOL_REGISTRY = {
    "query_order": {
        "description": "根据订单编号查询订单信息，包括订单状态、商品和金额。",
        "input_model": OrderQueryInput,
        "handler": query_order,
    },
    "query_logistics": {
        "description": "根据订单编号查询物流信息，包括物流公司、运单号和运输状态。",
        "input_model": LogisticsQueryInput,
        "handler": query_logistics,
    },
    "query_refund": {
        "description": "根据订单编号查询退款信息，包括退款状态、退款金额和退款进度。",
        "input_model": RefundQueryInput,
        "handler": query_refund,
    },
}


def get_tool_definitions():
    """生成 OpenAI Function Calling 工具定义。"""

    definitions = []

    for tool_name, tool_info in TOOL_REGISTRY.items():

        definitions.append({
            "type": "function",
            "function": {
                "name": tool_name,
                "description": tool_info["description"],
                "parameters": tool_info["input_model"].model_json_schema(),
            },
        })

    return definitions


def get_tool_info(tool_name: str):
    """获取工具注册信息。"""

    tool_info = TOOL_REGISTRY.get(tool_name)

    if tool_info is None:
        raise ValueError(f"未注册的工具：{tool_name}")

    return tool_info


def get_tool_input_model(tool_name: str):
    """获取工具参数模型。"""

    return get_tool_info(tool_name)["input_model"]


def validate_tool_arguments(tool_name: str, arguments: dict):
    """校验工具参数。"""

    input_model = get_tool_input_model(tool_name)

    return input_model.model_validate(arguments)
