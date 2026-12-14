
from typing import Any


class AcceptanceChecker:
    """
    Day19 综合验收器。

    检查：
    1. 测试用例和实际结果数量是否一致
    2. 测试用例 ID 是否重复
    3. Trace 是否与测试用例关联
    4. Trace ID 是否重复
    5. 评估统计是否一致
    6. Trace 是否包含敏感凭证字段
    """

    SENSITIVE_KEYS = {
        "api_key",
        "llm_api_key",
        "authorization",
        "access_token",
        "refresh_token",
        "secret",
        "password",
    }

    def __init__(self):
        self.checks = []

    def _record(
        self,
        name: str,
        passed: bool,
        detail: str,
    ):
        self.checks.append({
            "name": name,
            "passed": passed,
            "detail": detail,
        })

    @staticmethod
    def _get_case_id(trace: dict) -> str | None:
        """兼容从 Trace 顶层读取 case_id。"""

        if not isinstance(trace, dict):
            return None

        value = trace.get("case_id")
        return str(value) if value is not None else None

    @staticmethod
    def _get_trace_id(trace: dict) -> str | None:
        if not isinstance(trace, dict):
            return None

        value = trace.get("trace_id")
        return str(value) if value is not None else None

    def _check_sensitive_fields(
        self,
        value: Any,
        path: str = "root",
    ) -> list[str]:
        """递归检查是否出现敏感凭证字段名。"""

        findings = []

        if isinstance(value, dict):
            for key, child in value.items():
                key_text = str(key).lower()

                if key_text in self.SENSITIVE_KEYS:
                    findings.append(
                        f"{path}.{key}"
                    )

                findings.extend(
                    self._check_sensitive_fields(
                        child,
                        f"{path}.{key}",
                    )
                )

        elif isinstance(value, list):
            for index, child in enumerate(value):
                findings.extend(
                    self._check_sensitive_fields(
                        child,
                        f"{path}[{index}]",
                    )
                )

        return findings

    def check(
        self,
        test_cases: list[dict],
        actual_results: list[dict],
        trace_records: list[dict],
        evaluation_result: dict,
    ) -> dict:
        self.checks = []

        expected_ids = [
            str(case["id"])
            for case in test_cases
        ]

        duplicate_case_ids = (
            len(expected_ids) != len(set(expected_ids))
        )

        self._record(
            "测试用例 ID 唯一性",
            not duplicate_case_ids,
            (
                "测试用例 ID 无重复"
                if not duplicate_case_ids
                else "测试用例 ID 存在重复"
            ),
        )

        count_match = (
            len(test_cases) == len(actual_results)
        )

        self._record(
            "用例执行结果数量",
            count_match,
            (
                f"用例 {len(test_cases)} 条，"
                f"执行结果 {len(actual_results)} 条"
            ),
        )

        trace_case_ids = [
            self._get_case_id(trace)
            for trace in trace_records
        ]

        trace_case_ids = [
            case_id
            for case_id in trace_case_ids
            if case_id is not None
        ]

        trace_id_values = [
            self._get_trace_id(trace)
            for trace in trace_records
        ]

        trace_id_values = [
            trace_id
            for trace_id in trace_id_values
            if trace_id is not None
        ]

        trace_ids_unique = (
            len(trace_id_values) == len(set(trace_id_values))
        )

        self._record(
            "Trace ID 唯一性",
            trace_ids_unique,
            (
                "Trace ID 无重复"
                if trace_ids_unique
                else "发现重复 Trace ID"
            ),
        )

        missing_trace_cases = (
            set(expected_ids) - set(trace_case_ids)
        )

        duplicate_trace_cases = (
            len(trace_case_ids) != len(set(trace_case_ids))
        )

        self._record(
            "Trace 用例关联",
            not missing_trace_cases,
            (
                "所有用例均存在关联 Trace"
                if not missing_trace_cases
                else (
                    "缺少 Trace 的用例："
                    f"{sorted(missing_trace_cases)}"
                )
            ),
        )

        self._record(
            "每条用例 Trace 唯一性",
            not duplicate_trace_cases,
            (
                "每条用例最多对应一条 Trace"
                if not duplicate_trace_cases
                else "存在一条用例对应多条 Trace 的情况"
            ),
        )

        expected_total = len(test_cases)
        actual_total = evaluation_result.get("total")

        total_match = (
            actual_total == expected_total
        )

        self._record(
            "评估总数一致性",
            total_match,
            (
                f"数据集 {expected_total} 条，"
                f"评估结果 {actual_total} 条"
            ),
        )

        passed = evaluation_result.get("passed")
        failed = evaluation_result.get("failed")

        statistic_match = (
            isinstance(passed, int)
            and isinstance(failed, int)
            and passed + failed == actual_total
        )

        self._record(
            "评估统计一致性",
            statistic_match,
            (
                f"passed={passed}, failed={failed}, "
                f"total={actual_total}"
            ),
        )

        results = evaluation_result.get("results", [])

        result_ids = [
            str(item.get("case_id"))
            for item in results
            if isinstance(item, dict)
            and item.get("case_id") is not None
        ]

        evaluation_ids_match = (
            len(result_ids) == expected_total
            and set(result_ids) == set(expected_ids)
            and len(result_ids) == len(set(result_ids))
        )

        self._record(
            "评估结果用例覆盖",
            evaluation_ids_match,
            (
                "评估结果覆盖全部测试用例"
                if evaluation_ids_match
                else "评估结果缺少、重复或包含未知用例 ID"
            ),
        )

        sensitive_findings = (
            self._check_sensitive_fields(trace_records)
        )

        self._record(
            "Trace 凭证安全检查",
            not sensitive_findings,
            (
                "未发现敏感凭证字段"
                if not sensitive_findings
                else (
                    "发现疑似敏感字段："
                    f"{sensitive_findings}"
                )
            ),
        )

        passed_checks = sum(
            1 for item in self.checks
            if item["passed"]
        )

        failed_checks = (
            len(self.checks) - passed_checks
        )

        return {
            "total_checks": len(self.checks),
            "passed_checks": passed_checks,
            "failed_checks": failed_checks,
            "accepted": failed_checks == 0,
            "checks": self.checks,
        }
