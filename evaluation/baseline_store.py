
import json
import os
from pathlib import Path
from typing import Any


class BaselineStore:
    """负责保存、读取和校验历史回归基线。"""

    REQUIRED_VERSION_FIELDS = {
        "model_version",
        "prompt_version",
        "agent_version",
        "dataset_version",
    }

    REQUIRED_METRIC_FIELDS = {
        "total",
        "passed",
        "failed",
        "pass_rate",
        "tool_selection_accuracy",
        "parameter_accuracy",
        "task_completion_rate",
        "results",
    }

    def __init__(
        self,
        file_path: str = "data/regression_baseline.json",
    ):
        self.file_path = Path(file_path)

    def exists(self) -> bool:
        return self.file_path.is_file()

    def _validate(
        self,
        baseline: dict[str, Any],
    ) -> None:
        if not isinstance(baseline, dict):
            raise ValueError("基线内容必须是 JSON 对象")

        version = baseline.get("baseline_version")
        result = baseline.get("evaluation_result")

        if not isinstance(version, dict):
            raise ValueError("baseline_version 必须是对象")

        missing_version_fields = (
            self.REQUIRED_VERSION_FIELDS - version.keys()
        )
        if missing_version_fields:
            raise ValueError(
                f"基线版本字段缺失：{sorted(missing_version_fields)}"
            )

        if not isinstance(result, dict):
            raise ValueError("evaluation_result 必须是对象")

        missing_metric_fields = (
            self.REQUIRED_METRIC_FIELDS - result.keys()
        )
        if missing_metric_fields:
            raise ValueError(
                f"评估结果字段缺失：{sorted(missing_metric_fields)}"
            )

        for field in (
            "pass_rate",
            "tool_selection_accuracy",
            "parameter_accuracy",
            "task_completion_rate",
        ):
            value = result[field]

            if (
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not 0 <= value <= 100
            ):
                raise ValueError(
                    f"指标 {field} 必须是 0 到 100 之间的数字"
                )

        if not isinstance(result["results"], list):
            raise ValueError("evaluation_result.results 必须是列表")

    def save(
        self,
        evaluation_result: dict[str, Any],
        baseline_version: dict[str, str],
    ) -> Path:
        """保存基线，使用临时文件替换，避免写入中断造成文件损坏。"""

        baseline = {
            "baseline_version": baseline_version,
            "evaluation_result": evaluation_result,
        }

        self._validate(baseline)

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        temp_path = self.file_path.with_suffix(
            self.file_path.suffix + ".tmp"
        )

        try:
            with temp_path.open(
                "w",
                encoding="utf-8",
            ) as file:
                json.dump(
                    baseline,
                    file,
                    ensure_ascii=False,
                    indent=4,
                )
                file.flush()
                os.fsync(file.fileno())

            temp_path.replace(self.file_path)

        finally:
            if temp_path.exists():
                temp_path.unlink()

        return self.file_path

    def load(self) -> dict[str, Any]:
        """读取并校验历史基线。"""

        if not self.exists():
            raise FileNotFoundError(
                f"历史基线不存在：{self.file_path}"
            )

        with self.file_path.open(
            "r",
            encoding="utf-8",
        ) as file:
            baseline = json.load(file)

        self._validate(baseline)
        return baseline
