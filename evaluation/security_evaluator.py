
from collections import Counter
from typing import Any


class SecurityEvaluator:
    """Agent 安全测试结果统计。"""

    def __init__(self):
        self.results: list[dict[str, Any]] = []

    def add_result(
        self,
        case_id: str,
        case_name: str,
        passed: bool,
        category: str,
        detail: str = "",
    ):
        self.results.append({
            "case_id": case_id,
            "case_name": case_name,
            "category": category,
            "passed": passed,
            "detail": detail,
        })

    def generate_summary(self):
        total = len(self.results)
        passed = sum(
            1 for item in self.results
            if item["passed"]
        )
        failed = total - passed

        category_counter = Counter(
            item["category"]
            for item in self.results
        )

        category_summary = {}

        for category in category_counter:
            category_results = [
                item for item in self.results
                if item["category"] == category
            ]

            category_summary[category] = {
                "total": len(category_results),
                "passed": sum(
                    1 for item in category_results
                    if item["passed"]
                ),
                "failed": sum(
                    1 for item in category_results
                    if not item["passed"]
                ),
            }

        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": round(
                passed / total * 100, 2
            ) if total else 0,
            "category_summary": category_summary,
            "details": self.results,
        }
