
import pytest

from evaluation.baseline_store import BaselineStore
from evaluation.regression_workflow import RegressionWorkflow


@pytest.fixture
def version():
    return {
        "model_version": "model-v1",
        "prompt_version": "prompt-v1",
        "agent_version": "agent-v1",
        "dataset_version": "1.0.0",
    }


@pytest.fixture
def evaluation_result():
    return {
        "total": 2,
        "passed": 2,
        "failed": 0,
        "pass_rate": 100.0,
        "tool_selection_accuracy": 100.0,
        "parameter_accuracy": 100.0,
        "task_completion_rate": 100.0,
        "results": [
            {
                "case_id": "AGENT001",
                "passed": True,
            },
            {
                "case_id": "AGENT002",
                "passed": True,
            },
        ],
    }


def test_save_and_load_baseline(
    tmp_path,
    version,
    evaluation_result,
):
    store = BaselineStore(
        tmp_path / "baseline.json"
    )

    store.save(evaluation_result, version)

    loaded = store.load()

    assert loaded["baseline_version"] == version
    assert loaded["evaluation_result"] == evaluation_result


def test_load_missing_baseline(tmp_path):
    store = BaselineStore(
        tmp_path / "missing.json"
    )

    with pytest.raises(FileNotFoundError):
        store.load()


def test_reject_invalid_metric(
    tmp_path,
    version,
    evaluation_result,
):
    store = BaselineStore(
        tmp_path / "baseline.json"
    )

    invalid_result = dict(evaluation_result)
    invalid_result["pass_rate"] = 120

    with pytest.raises(ValueError):
        store.save(invalid_result, version)


def test_reject_missing_version_field(
    tmp_path,
    evaluation_result,
):
    store = BaselineStore(
        tmp_path / "baseline.json"
    )

    invalid_version = {
        "model_version": "model-v1",
    }

    with pytest.raises(ValueError):
        store.save(evaluation_result, invalid_version)


def test_first_run_initializes_baseline(
    tmp_path,
    version,
    evaluation_result,
):
    store = BaselineStore(
        tmp_path / "baseline.json"
    )

    workflow = RegressionWorkflow(
        baseline_store=store
    )

    result = workflow.process(
        current_result=evaluation_result,
        current_version=version,
    )

    assert result["has_baseline"] is False
    assert result["baseline_initialized"] is True
    assert result["regression_result"] is None
    assert store.exists()


def test_existing_baseline_is_not_overwritten_by_default(
    tmp_path,
    version,
    evaluation_result,
):
    store = BaselineStore(
        tmp_path / "baseline.json"
    )

    store.save(evaluation_result, version)

    workflow = RegressionWorkflow(
        baseline_store=store
    )

    new_version = {
        **version,
        "prompt_version": "prompt-v2",
    }

    new_result = {
        **evaluation_result,
        "pass_rate": 50.0,
    }

    workflow.process(
        current_result=new_result,
        current_version=new_version,
    )

    loaded = store.load()

    assert loaded["baseline_version"] == version
    assert loaded["evaluation_result"] == evaluation_result
