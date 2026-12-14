
from copy import deepcopy


class RegressionComparisonError(Exception):
    """回归对比异常。"""


class RegressionComparator:
    """
    Agent 新旧版本回归对比器。

    输入：
        旧版本 AgentEvaluator.evaluate_batch() 结果
        新版本 AgentEvaluator.evaluate_batch() 结果

    输出：
        用例变化分类
        质量指标变化
        版本信息
    """

    METRIC_FIELDS = (
        "pass_rate",
        "tool_selection_accuracy",
        "parameter_accuracy",
        "task_completion_rate",
    )

    VERSION_FIELDS = (
        "model_version",
        "prompt_version",
        "agent_version",
        "dataset_version",
    )

    CASE_CATEGORIES = (
        "regression",
        "fixed",
        "unchanged_pass",
        "unchanged_fail",
        "added",
        "removed",
    )

    def compare(
        self,
        baseline_result,
        current_result,
        baseline_version,
        current_version,
    ):
        self._validate_result(baseline_result, "baseline")
        self._validate_result(current_result, "current")

        baseline_cases = self._build_case_map(
            baseline_result["results"],
            "baseline",
        )

        current_cases = self._build_case_map(
            current_result["results"],
            "current",
        )

        baseline_version = self._validate_version(
            baseline_version,
            "baseline_version",
        )

        current_version = self._validate_version(
            current_version,
            "current_version",
        )

        case_changes = {
            category: []
            for category in self.CASE_CATEGORIES
        }

        all_case_ids = sorted(
            set(baseline_cases) | set(current_cases)
        )

        for case_id in all_case_ids:
            old_case = baseline_cases.get(case_id)
            new_case = current_cases.get(case_id)

            if old_case is None:
                category = "added"
            elif new_case is None:
                category = "removed"
            elif old_case["passed"] and not new_case["passed"]:
                category = "regression"
            elif not old_case["passed"] and new_case["passed"]:
                category = "fixed"
            elif old_case["passed"] and new_case["passed"]:
                category = "unchanged_pass"
            else:
                category = "unchanged_fail"

            case_changes[category].append({
                "case_id": case_id,
                "baseline": deepcopy(old_case),
                "current": deepcopy(new_case),
                "change_details": self._build_change_details(
                    old_case,
                    new_case,
                ),
            })

        metrics_diff = self._compare_metrics(
            baseline_result,
            current_result,
        )

        summary = {
            category: len(items)
            for category, items in case_changes.items()
        }

        summary["total_compared"] = len(all_case_ids)
        summary["regression_count"] = summary["regression"]
        summary["fixed_count"] = summary["fixed"]

        return {
            "baseline_version": baseline_version,
            "current_version": current_version,
            "summary": summary,
            "metrics_diff": metrics_diff,
            "case_changes": case_changes,
        }

    def _validate_result(self, result, name):
        if not isinstance(result, dict):
            raise RegressionComparisonError(
                f"{name}评估结果必须是 dict"
            )

        if "results" not in result:
            raise RegressionComparisonError(
                f"{name}缺少 results 字段"
            )

        if not isinstance(result["results"], list):
            raise RegressionComparisonError(
                f"{name}.results 必须是 list"
            )

        for field in self.METRIC_FIELDS:
            value = result.get(field)

            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 0 <= value <= 100
            ):
                raise RegressionComparisonError(
                    f"{name}.{field} 必须是 0 到 100 之间的数字"
                )

    def _build_case_map(self, cases, name):
        result = {}

        for case in cases:
            if not isinstance(case, dict):
                raise RegressionComparisonError(
                    f"{name}用例结果必须是 dict"
                )

            case_id = case.get("case_id")
            passed = case.get("passed")

            if not isinstance(case_id, str) or not case_id.strip():
                raise RegressionComparisonError(
                    f"{name}存在非法 case_id"
                )

            if not isinstance(passed, bool):
                raise RegressionComparisonError(
                    f"{name}用例 {case_id} 的 passed 必须是 bool"
                )

            if case_id in result:
                raise RegressionComparisonError(
                    f"{name}存在重复 case_id: {case_id}"
                )

            result[case_id] = case

        return result

    def _validate_version(self, version, name):
        if not isinstance(version, dict):
            raise RegressionComparisonError(
                f"{name}必须是 dict"
            )

        unknown_fields = set(version) - set(self.VERSION_FIELDS)

        if unknown_fields:
            raise RegressionComparisonError(
                f"{name}包含不支持的版本字段: {sorted(unknown_fields)}"
            )

        return {
            field: version.get(field)
            for field in self.VERSION_FIELDS
        }

    def _compare_metrics(self, baseline, current):
        result = {}

        for field in self.METRIC_FIELDS:
            old_value = baseline[field]
            new_value = current[field]

            result[field] = {
                "baseline": old_value,
                "current": new_value,
                "diff": round(new_value - old_value, 2),
            }

        return result

    def _build_change_details(self, old_case, new_case):
        if old_case is None or new_case is None:
            return []

        details = []

        if old_case["passed"] != new_case["passed"]:
            details.append("用例通过状态发生变化")

        for field in (
            "tool_selection",
            "parameter_accuracy",
            "task_completion",
        ):
            old_value = old_case.get(field)
            new_value = new_case.get(field)

            if old_value != new_value:
                details.append({
                    "field": field,
                    "baseline": old_value,
                    "current": new_value,
                })

        return details
