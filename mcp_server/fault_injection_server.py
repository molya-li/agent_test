
import asyncio
import os

from mcp.server.fastmcp import FastMCP


mcp = FastMCP("mcp-fault-injection-server")


@mcp.tool()
async def delay_response(seconds: float) -> dict:
    """模拟服务端延迟响应。"""
    await asyncio.sleep(seconds)

    return {
        "success": True,
        "delay_seconds": seconds,
    }


@mcp.tool()
async def echo(value: str) -> dict:
    """返回输入值，用于验证请求和响应对应关系。"""
    return {
        "success": True,
        "value": value,
    }


@mcp.tool()
def crash_server() -> dict:
    """模拟 Server 进程突然退出，仅用于故障注入测试。"""
    os._exit(2)


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
