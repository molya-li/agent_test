
import asyncio
import sys
from contextlib import AsyncExitStack
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class MCPClientError(Exception):
    """MCP Client 通信异常。"""


class MCPClient:
    def __init__(
        self,
        server_module: str = "mcp_server.server",
    ):
        self.server_module = server_module
        self._exit_stack = AsyncExitStack()
        self.session: ClientSession | None = None
        self._connected = False

    async def connect(self):
        """启动 MCP Server 子进程并建立 MCP 会话。"""
        if self._connected:
            return

        server_params = StdioServerParameters(
            command=sys.executable,
            args=["-m", self.server_module],
            cwd=str(PROJECT_ROOT),
        )

        try:
            read_stream, write_stream = (
                await self._exit_stack.enter_async_context(
                    stdio_client(server_params)
                )
            )

            self.session = await self._exit_stack.enter_async_context(
                ClientSession(read_stream, write_stream)
            )

            await self.session.initialize()
            self._connected = True

        except Exception as exc:
            await self._exit_stack.aclose()
            self._exit_stack = AsyncExitStack()
            self.session = None
            self._connected = False

            raise MCPClientError(
                f"MCP Server 连接失败：{type(exc).__name__}: {exc}"
            ) from exc

    async def list_tools(self) -> list[dict[str, Any]]:
        """发现 MCP Server 已注册的工具。"""
        self._ensure_connected()

        try:
            response = await self.session.list_tools()

            return [
                {
                    "name": tool.name,
                    "description": tool.description or "",
                    "input_schema": tool.inputSchema,
                }
                for tool in response.tools
            ]

        except Exception as exc:
            raise MCPClientError(
                f"MCP 工具发现失败：{type(exc).__name__}: {exc}"
            ) from exc

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        timeout: float | None = 30,
    ) -> dict[str, Any]:
        """调用 MCP 工具，支持请求超时。"""
        self._ensure_connected()

        if not tool_name:
            raise ValueError("工具名称不能为空")

        if not isinstance(arguments, dict):
            raise ValueError("工具参数必须是字典")

        if timeout is not None and timeout <= 0:
            raise ValueError("timeout 必须大于 0")

        try:
            request = self.session.call_tool(
                name=tool_name,
                arguments=arguments,
            )

            if timeout is None:
                result = await request
            else:
                result = await asyncio.wait_for(
                    request,
                    timeout=timeout,
                )

            structured_content = getattr(
                result,
                "structuredContent",
                None,
            )

            content_items = []

            for item in getattr(result, "content", []):
                if hasattr(item, "text"):
                    content_items.append({
                        "type": "text",
                        "text": item.text,
                    })
                else:
                    content_items.append({
                        "type": type(item).__name__,
                    })

            return {
                "is_error": bool(
                    getattr(result, "isError", False)
                ),
                "structured_content": structured_content,
                "content": content_items,
            }

        except asyncio.TimeoutError as exc:
            raise MCPClientError(
                f"MCP 工具调用超时：{tool_name}，"
                f"超时时间：{timeout} 秒"
            ) from exc

        except Exception as exc:
            raise MCPClientError(
                f"MCP 工具调用失败：{type(exc).__name__}: {exc}"
            ) from exc

    def _ensure_connected(self):
        if not self._connected or self.session is None:
            raise MCPClientError("MCP Client 尚未建立连接")

    async def close(self):
        """安全关闭 MCP 会话及 Server 子进程。"""
        try:
            await self._exit_stack.aclose()
        finally:
            self.session = None
            self._connected = False
            self._exit_stack = AsyncExitStack()

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        await self.close()
