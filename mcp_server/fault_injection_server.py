
import asyncio
import os

from pydantic import BaseModel
from mcp.server.fastmcp import FastMCP


mcp = FastMCP("mcp-fault-injection-server")


class EchoResult(BaseModel):
    """Echo 工具的结构化返回模型。"""

    success: bool
    value: str


class DelayResponseResult(BaseModel):
    """延迟响应工具的结构化返回模型。"""

    success: bool
    delay_seconds: float


@mcp.tool(structured_output=True)
async def echo(value: str) -> EchoResult:
    """
    回显请求内容，用于测试 MCP 并发调用和请求隔离。
    """
    return EchoResult(
        success=True,
        value=value,
    )


@mcp.tool(structured_output=True)
async def delay_response(seconds: float) -> DelayResponseResult:
    """
    延迟指定时间后返回，用于测试 MCP 请求超时。
    """
    if seconds < 0:
        raise ValueError("延迟时间不能小于 0")

    await asyncio.sleep(seconds)

    return DelayResponseResult(
        success=True,
        delay_seconds=seconds,
    )


@mcp.tool()
def crash_server() -> None:
    """
    主动终止 MCP Server 进程，用于测试异常退出和断连恢复。
    """
    os._exit(2)


def main():
    """通过标准输入输出启动故障注入 MCP Server。"""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
