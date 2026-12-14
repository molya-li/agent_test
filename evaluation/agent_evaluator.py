from typing import Any


class AgentEvaluator:
    """
    MCP Agent 自动化评估器。
    """

    def evaluate_case(
        self,
        test_case: dict[str, Any],
        actual_result: dict[str, Any],
    ) -> dict[str, Any]:
        """
        评估单条 Agent 测试用例。
        """

        expected_tools = test_case.get(
            "expected_tools",
            []
        )

        expected_params = test_case.get(
            "expected_params",
            {}
        )

        expected_status = test_case.get(
            "expected_task_status"
        )

        actual_tool_calls = actual_result.get(
            "tool_calls",
            []
        )

        actual_status = actual_result.get(
            "task_status"
        )

        if not isinstance(actual_tool_calls, list):
            raise ValueError(
                "actual_result.tool_calls 必须是数组"
            )

        actual_tools = []

        actual_params = {}

        for call in actual_tool_calls:

            if not isinstance(call, dict):
                raise ValueError(
                    "tool_calls 中的每个元素必须是 object"
                )

            tool_name = call.get("tool_name")

            arguments = call.get("arguments")

            if not isinstance(tool_name, str) or not tool_name:
                raise ValueError(
                    "工具名称非法"
                )

            if not isinstance(arguments, dict):
                raise ValueError(
                    f"{tool_name} 的 arguments 必须是 object"
                )

            actual_tools.append(tool_name)

            # 同一个工具多次调用时，保留完整调用序列。
            actual_params.setdefault(
                tool_name,
                []
            ).append(arguments)

        expected_tools_match = (
            expected_tools == actual_tools
        )

        expected_params_match = (
            self._normalize_expected_params(expected_params)
            == actual_params
        )

        task_status_match = (
            expected_status == actual_status
        )

        passed = (
            expected_tools_match
            and expected_params_match
            and task_status_match
        )

        return {
            "case_id": test_case.get("case_id"),
            "scenario": test_case.get("scenario"),

            "passed": passed,

            "tool_selection": {
                "passed": expected_tools_match,
                "expected": expected_tools,
                "actual": actual_tools,
            },

            "parameter_accuracy": {
                "passed": expected_params_match,
                "expected": expected_params,
                "actual": actual_params,
            },

            "task_completion": {
                "passed": task_status_match,
                "expected": expected_status,
                "actual": actual_status,
            },
        }

    @staticmethod
    def _normalize_expected_params(
        expected_params: dict[str, Any]
    ) -> dict[str, list]:
        """
        将预期参数转换为与实际调用序列一致的结构。
        """

        return {
            tool_name: (
                value if isinstance(value, list)
                else [value]
            )
            for tool_name, value in expected_params.items()
        }

    def evaluate_batch(
        self,
        test_cases: list[dict[str, Any]],
        actual_results: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        批量评估测试结果。
        """

        if len(test_cases) != len(actual_results):
            raise ValueError(
                "测试用例数量与实际结果数量不一致"
            )

        results = []

        for test_case, actual_result in zip(
            test_cases,
            actual_results
        ):
            results.append(
                self.evaluate_case(
                    test_case,
                    actual_result
                )
            )

        total = len(results)

        passed = sum(
            1 for item in results
            if item["passed"]
        )

        failed = total - passed

        tool_passed = sum(
            1 for item in results
            if item["tool_selection"]["passed"]
        )

        parameter_passed = sum(
            1 for item in results
            if item["parameter_accuracy"]["passed"]
        )

        task_passed = sum(
            1 for item in results
            if item["task_completion"]["passed"]
        )

        def percentage(count):
            if total == 0:
                return 0.0

            return round(
                count / total * 100,
                2
            )

        return {
            "total": total,
            "passed": passed,
            "failed": failed,

            "pass_rate": percentage(passed),

            "tool_selection_accuracy": percentage(
                tool_passed
            ),

            "parameter_accuracy": percentage(
                parameter_passed
            ),

            "task_completion_rate": percentage(
                task_passed
            ),

            "results": results,
        }