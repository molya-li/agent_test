
# MCP 工具安全白名单

# frozenset 是 Python 内置类型，不需要 import
ALLOWED_MCP_TOOLS = frozenset({
    "query_order",
    "query_logistics",
    "query_refund",
})


def is_tool_allowed(tool_name: str) -> bool:
    """
    判断 MCP 工具是否在安全白名单中。

    Args:
        tool_name: MCP 工具名称

    Returns:
        True：允许调用
        False：禁止调用
    """
    if not isinstance(tool_name, str):
        return False

    return tool_name in ALLOWED_MCP_TOOLS


def get_allowed_tools() -> list:
    """返回允许调用的 MCP 工具列表。"""
    return sorted(ALLOWED_MCP_TOOLS)
