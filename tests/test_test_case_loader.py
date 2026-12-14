import json

import pytest

from evaluation.test_case_loader import (
    TestCaseLoader,
    TestDatasetError,
)

@pytest.mark.smoke
def test_load_dataset():
    """
    验证正常加载数据集。
    """

    loader = TestCaseLoader()

    dataset = loader.load()

    assert dataset["dataset_name"] == "MCP Agent Test Dataset"
    assert dataset["version"] == "1.0.0"
    assert len(dataset["cases"]) == 5


def test_get_case_by_id():
    """
    根据用例编号获取测试数据。
    """

    loader = TestCaseLoader()

    case = loader.get_case("AGENT001")

    assert case["scenario"] == "查询订单物流"
    assert case["expected_tools"] == ["query_logistics"]


def test_filter_by_category():
    """
    根据业务分类筛选。
    """

    loader = TestCaseLoader()

    cases = loader.get_cases(category="order")

    assert len(cases) == 2

    assert all(
        case["category"] == "order"
        for case in cases
    )


def test_filter_by_tags():
    """
    根据标签筛选。
    """

    loader = TestCaseLoader()

    cases = loader.get_cases(tags=["exception"])

    assert len(cases) == 1
    assert cases[0]["case_id"] == "AGENT004"


def test_duplicate_case_id_rejected(tmp_path):
    """
    重复 case_id 必须被拦截。
    """

    dataset = {
        "dataset_name": "test",
        "version": "1.0.0",
        "cases": [
            {
                "case_id": "CASE001",
                "scenario": "场景一",
                "category": "order",
                "user_input": "查询订单",
                "expected_tools": [],
                "expected_params": {},
                "expected_task_status": "success",
                "tags": [],
            },
            {
                "case_id": "CASE001",
                "scenario": "场景二",
                "category": "order",
                "user_input": "查询订单",
                "expected_tools": [],
                "expected_params": {},
                "expected_task_status": "success",
                "tags": [],
            },
        ],
    }

    file_path = tmp_path / "duplicate.json"

    file_path.write_text(
        json.dumps(dataset, ensure_ascii=False),
        encoding="utf-8"
    )

    loader = TestCaseLoader(file_path)

    with pytest.raises(
        TestDatasetError,
        match="测试用例编号重复"
    ):
        loader.load()


def test_invalid_expected_status_rejected(tmp_path):
    """
    非法任务状态必须被拦截。
    """

    dataset = {
        "dataset_name": "test",
        "version": "1.0.0",
        "cases": [
            {
                "case_id": "CASE001",
                "scenario": "测试",
                "category": "order",
                "user_input": "查询订单",
                "expected_tools": [],
                "expected_params": {},
                "expected_task_status": "unknown",
                "tags": [],
            }
        ],
    }

    file_path = tmp_path / "invalid_status.json"

    file_path.write_text(
        json.dumps(dataset, ensure_ascii=False),
        encoding="utf-8"
    )

    loader = TestCaseLoader(file_path)

    with pytest.raises(
        TestDatasetError,
        match="expected_task_status 非法"
    ):
        loader.load()


def test_missing_dataset_rejected(tmp_path):
    """
    不存在的数据集文件必须报错。
    """

    loader = TestCaseLoader(
        tmp_path / "not_exists.json"
    )

    with pytest.raises(
        TestDatasetError,
        match="测试数据集不存在"
    ):
        loader.load()