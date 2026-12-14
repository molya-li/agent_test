
import logging
from typing import Any

from config.mcp_security import is_tool_allowed


logger = logging.getLogger(__name__)


class MCPToolSecurityError(Exception):
    """MCP 工具安全校验异常。"""


class MCPToolAdapter:

    @staticmethod
    def to_openai_tools(
        mcp_tools: list[dict[str, Any]],
    ) -> list[dict]:

        openai_tools = []
        seen_names = set()

        for tool in mcp_tools:
            name = tool.get("name")
            description = tool.get("description", "")
            input_schema = tool.get("input_schema")

            if not isinstance(name, str) or not name.strip():
                raise MCPToolSecurityError("MCP 工具名称非法")

            if name in seen_names:
                raise MCPToolSecurityError(
                    f"MCP 工具名称重复：{name}"
                )

            seen_names.add(name)

            # 权限检查：不允许未授权工具进入 LLM 工具列表
            if not is_tool_allowed(name):
                logger.warning(
                    "发现未授权 MCP 工具，已拦截：%s",
                    name,
                )
                continue

            if not isinstance(description, str):
                raise MCPToolSecurityError(
                    f"MCP 工具描述格式非法：{name}"
                )

            if not isinstance(input_schema, dict):
                raise MCPToolSecurityError(
                    f"MCP 工具 Schema 格式非法：{name}"
                )

            if input_schema.get("type") != "object":
                raise MCPToolSecurityError(
                    f"MCP 工具参数必须是 object：{name}"
                )

            properties = input_schema.get("properties", {})

            if not isinstance(properties, dict):
                raise MCPToolSecurityError(
                    f"MCP 工具 properties 格式非法：{name}"
                )

            required = input_schema.get("required", [])

            if not isinstance(required, list):
                raise MCPToolSecurityError(
                    f"MCP 工具 required 格式非法：{name}"
                )

            if not all(
                isinstance(item, str) and item in properties
                for item in required
            ):
                raise MCPToolSecurityError(
                    f"MCP 工具 required 字段非法：{name}"
                )

            openai_tools.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": description,
                    "parameters": dict(input_schema),
                },
            })

        return openai_tools
