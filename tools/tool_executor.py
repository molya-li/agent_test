
import json
import logging

from pydantic import ValidationError

from tools.schemas import ToolResult
from tools.tool_registry import get_tool_info


logger = logging.getLogger(__name__)


class ToolExecutor:
    """Agent 工具执行引擎。"""

    def execute_tool_call(self, tool_call):
        """
        执行大模型返回的单个工具调用。

        tool_call 结构：
        {
            "id": "call_xxx",
            "function": {
                "name": "query_order",
                "arguments": "{\"order_id\": \"A001\"}"
            }
        }
        """

        tool_call_id = self._get_value(tool_call, "id", "")

        function = self._get_value(
            tool_call,
            "function",
            {},
        )

        tool_name = self._get_value(
            function,
            "name",
            "",
        )

        arguments = self._get_value(
            function,
            "arguments",
            "",
        )

        result = self._execute(
            tool_name=tool_name,
            arguments=arguments,
        )

        return {
            "tool_call_id": tool_call_id,
            "role": "tool",
            "name": tool_name or "unknown",
            "content": json.dumps(
                result.model_dump(),
                ensure_ascii=False,
            ),
        }

    def execute_tool_calls(self, tool_calls):
        """按顺序执行一组工具调用。"""

        return [
            self.execute_tool_call(tool_call)
            for tool_call in tool_calls
        ]

    def _execute(self, tool_name, arguments):
        """完成工具查找、参数校验和函数执行。"""

        if not tool_name:
            return self._failure(
                "unknown",
                "工具名称不能为空",
            )

        try:
            tool_info = get_tool_info(tool_name)

        except ValueError:
            return self._failure(
                tool_name,
                f"未注册的工具：{tool_name}",
            )

        try:
            if isinstance(arguments, str):
                arguments = json.loads(arguments)

            if not isinstance(arguments, dict):
                return self._failure(
                    tool_name,
                    "工具参数必须是 JSON 对象",
                )

        except json.JSONDecodeError:
            return self._failure(
                tool_name,
                "工具参数不是合法的 JSON",
            )

        try:
            input_model = tool_info["input_model"]

            validated_params = input_model.model_validate(
                arguments
            )

        except ValidationError as exc:
            return self._failure(
                tool_name,
                f"工具参数校验失败：{exc}",
            )

        try:
            handler = tool_info["handler"]

            result = handler(validated_params)

            if not isinstance(result, ToolResult):
                return self._failure(
                    tool_name,
                    "工具返回结果格式不正确",
                )

            return result

        except Exception as exc:
            logger.exception(
                "工具执行异常，工具名称：%s",
                tool_name,
            )

            return self._failure(
                tool_name,
                f"工具执行异常：{type(exc).__name__}",
            )

    @staticmethod
    def _failure(tool_name, error):
        return ToolResult(
            tool_name=tool_name,
            success=False,
            error=error,
        )

    @staticmethod
    def _get_value(obj, key, default=None):
        """同时支持 SDK 对象和字典，方便测试。"""

        if isinstance(obj, dict):
            return obj.get(key, default)

        return getattr(obj, key, default)
