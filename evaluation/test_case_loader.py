import json
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_DATASET_PATH = (
    PROJECT_ROOT / "data" / "agent_test_cases.json"
)
class TestDatasetError(Exception):
    __test__ = False

    # 保留原有实现


class TestCaseLoader:
    __test__ = False


class TestDatasetError(Exception):
    """测试数据集异常。"""


class TestCaseLoader:
    REQUIRED_CASE_FIELDS = {
        "case_id",
        "scenario",
        "category",
        "user_input",
        "expected_tools",
        "expected_params",
        "expected_task_status",
        "tags",
    }

    VALID_TASK_STATUSES = {
        "success",
        "business_failure",
        "execution_failure",
    }

    def __init__(self, dataset_path=None):
        self.dataset_path = Path(
            dataset_path or DEFAULT_DATASET_PATH
        )

    def load(self) -> dict[str, Any]:
        """
        加载并校验完整测试数据集。
        """

        if not self.dataset_path.exists():
            raise TestDatasetError(
                f"测试数据集不存在：{self.dataset_path}"
            )

        try:
            with self.dataset_path.open(
                "r",
                encoding="utf-8"
            ) as file:
                dataset = json.load(file)

        except json.JSONDecodeError as exc:
            raise TestDatasetError(
                f"JSON 格式错误：{exc}"
            ) from exc

        if not isinstance(dataset, dict):
            raise TestDatasetError(
                "测试数据集根节点必须是 object"
            )

        if not isinstance(dataset.get("dataset_name"), str):
            raise TestDatasetError(
                "dataset_name 必须是字符串"
            )

        if not isinstance(dataset.get("version"), str):
            raise TestDatasetError(
                "version 必须是字符串"
            )

        cases = dataset.get("cases")

        if not isinstance(cases, list):
            raise TestDatasetError(
                "cases 必须是数组"
            )

        self._validate_cases(cases)

        return dataset

    def _validate_cases(self, cases):
        """
        校验每条测试用例。
        """

        seen_case_ids = set()

        for index, case in enumerate(cases):

            if not isinstance(case, dict):
                raise TestDatasetError(
                    f"第 {index + 1} 条用例必须是 object"
                )

            missing_fields = (
                self.REQUIRED_CASE_FIELDS
                - set(case.keys())
            )

            if missing_fields:
                raise TestDatasetError(
                    f"第 {index + 1} 条用例缺少字段："
                    f"{sorted(missing_fields)}"
                )

            case_id = case["case_id"]

            if not isinstance(case_id, str) or not case_id.strip():
                raise TestDatasetError(
                    f"第 {index + 1} 条用例 case_id 非法"
                )

            if case_id in seen_case_ids:
                raise TestDatasetError(
                    f"测试用例编号重复：{case_id}"
                )

            seen_case_ids.add(case_id)

            if not isinstance(case["user_input"], str):
                raise TestDatasetError(
                    f"{case_id} 的 user_input 必须是字符串"
                )

            if not case["user_input"].strip():
                raise TestDatasetError(
                    f"{case_id} 的 user_input 不能为空"
                )

            if not isinstance(case["expected_tools"], list):
                raise TestDatasetError(
                    f"{case_id} 的 expected_tools 必须是数组"
                )

            if not all(
                isinstance(name, str) and name.strip()
                for name in case["expected_tools"]
            ):
                raise TestDatasetError(
                    f"{case_id} 的 expected_tools 存在非法工具名称"
                )

            if not isinstance(case["expected_params"], dict):
                raise TestDatasetError(
                    f"{case_id} 的 expected_params 必须是 object"
                )

            if not isinstance(case["tags"], list):
                raise TestDatasetError(
                    f"{case_id} 的 tags 必须是数组"
                )

            if case["expected_task_status"] not in self.VALID_TASK_STATUSES:
                raise TestDatasetError(
                    f"{case_id} 的 expected_task_status 非法"
                )

            expected_tools = set(case["expected_tools"])
            expected_params = set(case["expected_params"])

            if expected_tools != expected_params:
                raise TestDatasetError(
                    f"{case_id} 的 expected_tools "
                    "和 expected_params 工具名称不一致"
                )

    def get_cases(
        self,
        category=None,
        tags=None,
    ) -> list[dict]:
        """
        根据分类或标签筛选测试用例。
        """

        dataset = self.load()

        cases = dataset["cases"]

        if category:
            cases = [
                case for case in cases
                if case["category"] == category
            ]

        if tags:
            required_tags = set(tags)

            cases = [
                case for case in cases
                if required_tags.issubset(set(case["tags"]))
            ]

        return cases

    def get_case(self, case_id: str) -> dict:
        """
        根据用例编号查询单条测试用例。
        """

        dataset = self.load()

        for case in dataset["cases"]:
            if case["case_id"] == case_id:
                return case

        raise TestDatasetError(
            f"测试用例不存在：{case_id}"
        )