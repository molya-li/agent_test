
import pytest

from evaluation.regression_comparator import (
    RegressionComparator,
    RegressionComparisonError,
)


@pytest.fixture
def comparator():
    return RegressionComparator()


@pytest.fixture
def baseline_result():
    return {
        "total": 4,
        "passed": 2,
        "failed": 2,
        "pass_rate": 50.0,
        "tool_selection_accuracy": 75.0,
        "parameter_accuracy": 75.0,
        "task_completion_rate": 75.0,
        "results": [
            {
                "case_id": "AGENT001",
                "passed": True,
                "tool_selection": True,
                "parameter_accuracy": True,
                "task_completion": True,
            },
            {
                "case_id": "AGENT002",
                "passed": False,
                "tool_selection": False,
                "parameter_accuracy": True,
                "task_completion": True,
            },
            {
                "case_id": "AGENT003",
                "passed": True,
                "tool_selection": True,
                "parameter_accuracy": True,
                "task_completion": True,
            },
            {
                "case_id": "AGENT004",
                "passed": False,
                "tool_selection": True,
                "parameter_accuracy": False,
                "task_completion": True,
            },
        ],
    }


@pytest.fixture
def current_result():
    return {
        "total": 4,
        "passed": 3,
        "failed": 1,
        "pass_rate": 75.0,
        "tool_selection_accuracy": 75.0,
        "parameter_accuracy": 100.0,
        "task_completion_rate": 100.0,
        "results": [
            {
                "case_id": "AGENT001",
                "passed": False,
                "tool_selection": False,
                "parameter_accuracy": True,
                "task_completion": True,
            },
            {
                "case_id": "AGENT002",
                "passed": True,
                "tool_selection": True,
                "parameter_accuracy": True,
                "task_completion": True,
            },
            {
                "case_id": "AGENT003",
                "passed": True,
                "tool_selection": True,
                "parameter_accuracy": True,
                "task_completion": True,
            },
            {
                "case_id": "AGENT005",
                "passed": True,
                "tool_selection": True,
                "parameter_accuracy": True,
                "task_completion": True,
            },
        ],
    }


@pytest.fixture
def versions():
    return (
        {
            "model_version": "deepseek-v4.1",
            "prompt_version": "1.0",
            "agent_version": "1.0",
            "dataset_version": "1.0.0",
        },
        {
            "model_version": "deepseek-v4.1",
            "prompt_version": "1.1",
            "agent_version": "1.1",
            "dataset_version": "1.0.0",
        },
    )


def test_compare_all_case_categories(
    comparator,
    baseline_result,
    current_result,
    versions,
):
    old_version, new_version = versions

    report = comparator.compare(
        baseline_result,
        current_result,
        old_version,
        new_version,
    )

    changes = report["case_changes"]

    assert [x["case_id"] for x in changes["regression"]] == [
        "AGENT001"
    ]

    assert [x["case_id"] for x in changes["fixed"]] == [
        "AGENT002"
    ]

    assert [x["case_id"] for x in changes["unchanged_pass"]] == [
        "AGENT003"
    ]

    assert [x["case_id"] for x in changes["removed"]] == [
        "AGENT004"
    ]

    assert [x["case_id"] for x in changes["added"]] == [
        "AGENT005"
    ]

    assert changes["unchanged_fail"] == []


def test_compare_metrics(
    comparator,
    baseline_result,
    current_result,
    versions,
):
    report = comparator.compare(
        baseline_result,
        current_result,
        *versions,
    )

    assert report["metrics_diff"]["pass_rate"]["diff"] == 25.0

    assert (
        report["metrics_diff"]["parameter_accuracy"]["diff"]
        == 25.0
    )

    assert (
        report["metrics_diff"]["task_completion_rate"]["diff"]
        == 25.0
    )


def test_duplicate_case_id_should_fail(
    comparator,
    baseline_result,
    current_result,
    versions,
):
    baseline_result["results"].append(
        baseline_result["results"][0]
    )

    with pytest.raises(
        RegressionComparisonError,
        match="重复 case_id",
    ):
        comparator.compare(
            baseline_result,
            current_result,
            *versions,
        )


def test_invalid_metric_should_fail(
    comparator,
    baseline_result,
    current_result,
    versions,
):
    current_result["pass_rate"] = 101

    with pytest.raises(
        RegressionComparisonError,
        match="pass_rate",
    ):
        comparator.compare(
            baseline_result,
            current_result,
            *versions,
        )


def test_empty_results(
    comparator,
    versions,
):
    empty_result = {
        "total": 0,
        "passed": 0,
        "failed": 0,
        "pass_rate": 0,
        "tool_selection_accuracy": 0,
        "parameter_accuracy": 0,
        "task_completion_rate": 0,
        "results": [],
    }

    report = comparator.compare(
        empty_result,
        empty_result,
        *versions,
    )

    assert report["summary"]["total_compared"] == 0


def test_version_information(
    comparator,
    baseline_result,
    current_result,
    versions,
):
    report = comparator.compare(
        baseline_result,
        current_result,
        *versions,
    )

    assert report["baseline_version"]["prompt_version"] == "1.0"
    assert report["current_version"]["prompt_version"] == "1.1"


def test_invalid_version_field(
    comparator,
    baseline_result,
    current_result,
    versions,
):
    old_version, new_version = versions
    new_version["api_key"] = "must_not_be_accepted"

    with pytest.raises(
        RegressionComparisonError,
        match="不支持的版本字段",
    ):
        comparator.compare(
            baseline_result,
            current_result,
            old_version,
            new_version,
        )


def test_invalid_case_status(
    comparator,
    baseline_result,
    current_result,
    versions,
):
    baseline_result["results"][0]["passed"] = "true"

    with pytest.raises(
        RegressionComparisonError,
        match="passed 必须是 bool",
    ):
        comparator.compare(
            baseline_result,
            current_result,
            *versions,
        )
def test_unchanged_fail(comparator, versions):
    old = {
        "pass_rate": 0,
        "tool_selection_accuracy": 0,
        "parameter_accuracy": 0,
        "task_completion_rate": 0,
        "results": [
            {"case_id": "AGENT009", "passed": False}
        ],
    }

    new = {
        "pass_rate": 0,
        "tool_selection_accuracy": 0,
        "parameter_accuracy": 0,
        "task_completion_rate": 0,
        "results": [
            {"case_id": "AGENT009", "passed": False}
        ],
    }

    report = comparator.compare(old, new, *versions)

    assert len(report["case_changes"]["unchanged_fail"]) == 1