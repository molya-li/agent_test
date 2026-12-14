
from typing import Any

from evaluation.baseline_store import BaselineStore
from evaluation.regression_comparator import RegressionComparator


class RegressionWorkflow:
    """
    管理真实评估结果与历史基线之间的回归比较。

    首次执行：
        保存初始基线，不生成虚假的回归结果。

    后续执行：
        使用历史基线和当前评估结果进行比较。

    update_baseline=True：
        在比较完成后，用当前结果更新基线。
        默认不自动更新，避免把未审核的版本覆盖成基线。
    """

    def __init__(
        self,
        baseline_store: BaselineStore | None = None,
        comparator: RegressionComparator | None = None,
    ):
        self.baseline_store = (
            baseline_store or BaselineStore()
        )
        self.comparator = (
            comparator or RegressionComparator()
        )

    def process(
        self,
        current_result: dict[str, Any],
        current_version: dict[str, str],
        update_baseline: bool = False,
    ) -> dict[str, Any]:

        # 第一次执行：不存在历史基线。
        if not self.baseline_store.exists():
            self.baseline_store.save(
                evaluation_result=current_result,
                baseline_version=current_version,
            )

            return {
                "has_baseline": False,
                "baseline_initialized": True,
                "baseline_updated": True,
                "regression_result": None,
                "message": "首次执行，已将当前真实评估结果保存为初始基线。",
            }

        # 读取上一版真实评估结果。
        baseline = self.baseline_store.load()

        baseline_result = baseline["evaluation_result"]
        baseline_version = baseline["baseline_version"]

        # 与当前版本进行回归比较。
        regression_result = self.comparator.compare(
            baseline_result=baseline_result,
            current_result=current_result,
            baseline_version=baseline_version,
            current_version=current_version,
        )

        # 只有显式允许时才更新基线。
        if update_baseline:
            self.baseline_store.save(
                evaluation_result=current_result,
                baseline_version=current_version,
            )

        return {
            "has_baseline": True,
            "baseline_initialized": False,
            "baseline_updated": update_baseline,
            "regression_result": regression_result,
            "message": (
                "回归比较完成，历史基线已更新。"
                if update_baseline
                else "回归比较完成，历史基线保持不变。"
            ),
        }
