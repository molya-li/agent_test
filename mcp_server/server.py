
import logging
from typing import Any

from mcp.server.fastmcp import FastMCP
from pydantic import ValidationError

from tools.schemas import ToolResult
from tools.tool_registry import get_tool_info

logger = logging.getLogger(__name__)

# 创建 MCP Server
mcp = FastMCP("ecommerce-after-sales-server")


def _execute_business_tool(
    tool_name: str,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    """
    统一执行入口：
    MCP 参数 -> Pydantic 校验 -> 业务工具 -> ToolResult
    """
    try:
        tool_info = get_tool_info(tool_name)

        input_model = tool_info["input_model"]
        validated_params = input_model.model_validate(arguments)

        handler = tool_info["handler"]
        result = handler(validated_params)

        if not isinstance(result, ToolResult):
            return ToolResult(
                tool_name=tool_name,
                success=False,
                error="业务工具返回结果格式不正确",
            ).model_dump()

        return result.model_dump()

    except ValidationError as exc:
        return ToolResult(
            tool_name=tool_name,
            success=False,
            error=f"参数校验失败：{exc}",
        ).model_dump()

    except ValueError as exc:
        return ToolResult(
            tool_name=tool_name,
            success=False,
            error=str(exc),
        ).model_dump()

    except Exception as exc:
        logger.exception("MCP 工具执行异常：%s", tool_name)

        return ToolResult(
            tool_name=tool_name,
            success=False,
            error=f"工具执行异常：{type(exc).__name__}",
        ).model_dump()


@mcp.tool()
def query_order(order_id: str) -> dict:
    """
    根据订单编号查询订单信息，包括订单状态、商品和金额。
    """
    return _execute_business_tool(
        tool_name="query_order",
        arguments={"order_id": order_id},
    )


@mcp.tool()
def query_logistics(order_id: str) -> dict:
    """
    根据订单编号查询物流信息，包括物流公司、运单号和运输状态。
    """
    return _execute_business_tool(
        tool_name="query_logistics",
        arguments={"order_id": order_id},
    )


@mcp.tool()
def query_refund(order_id: str) -> dict:
    """
    根据订单编号查询退款信息，包括退款状态、退款金额和退款进度。
    """
    return _execute_business_tool(
        tool_name="query_refund",
        arguments={"order_id": order_id},
    )


def _enable_strict_tool_argument_validation() -> None:
    """
    开启 MCP Server 严格参数校验。

    1. 所有工具的 JSON Schema 禁止额外字段。
    2. 底层 MCP Server 开启 validate_input。
    3. 在工具执行之前校验客户端传入的原始 arguments。
    """

    # 第一步：修改所有已注册工具的 JSON Schema
    for registered_tool in mcp._tool_manager.list_tools():
        registered_tool.parameters["additionalProperties"] = False

    # 第二步：重新注册底层 MCP CallTool 处理器
    # 覆盖 FastMCP 默认的 validate_input=False 配置。
    @mcp._mcp_server.call_tool(validate_input=True)
    async def strict_call_tool(
        name: str,
        arguments: dict[str, Any],
    ) -> Any:
        """
        通过严格参数校验后，再交给 FastMCP 执行业务工具。
        """
        return await mcp.call_tool(name, arguments)


# 必须在三个工具全部注册之后执行
_enable_strict_tool_argument_validation()


def main():
    """
    通过标准输入输出启动 MCP Server。
    stdout 由 MCP 协议使用，不要在这里 print 普通日志。
    """
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
