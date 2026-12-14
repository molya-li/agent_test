import pytest

from evaluation.agent_evaluator import AgentEvaluator


@pytest.fixture
def evaluator():
    return AgentEvaluator()


@pytest.fixture
def test_case():
    return {
        "case_id": "AGENT001",
        "scenario": "查询订单物流",
        "expected_tools": [
            "query_logistics"
        ],
        "expected_params": {
            "query_logistics": {
                "order_id": "A001"
            }
        },
        "expected_task_status": "success",
    }


def test_agent_evaluation_success(
    evaluator,
    test_case
):
    """
    工具、参数和任务状态全部正确。
    """

    actual_result = {
        "tool_calls": [
            {
                "tool_name": "query_logistics",
                "arguments": {
                    "order_id": "A001"
                },
            }
        ],
        "task_status": "success",
    }

    result = evaluator.evaluate_case(
        test_case,
        actual_result
    )

    assert result["passed"] is True

    assert result["tool_selection"]["passed"] is True

    assert result["parameter_accuracy"]["passed"] is True

    assert result["task_completion"]["passed"] is True


def test_wrong_tool_selection(
    evaluator,
    test_case
):
    """
    Agent 选择了错误工具。
    """

    actual_result = {
        "tool_calls": [
            {
                "tool_name": "query_order",
                "arguments": {
                    "order_id": "A001"
                },
            }
        ],
        "task_status": "success",
    }

    result = evaluator.evaluate_case(
        test_case,
        actual_result
    )

    assert result["passed"] is False

    assert result["tool_selection"]["passed"] is False


def test_wrong_tool_parameters(
    evaluator,
    test_case
):
    """
    工具选对了，但是参数错误。
    """

    actual_result = {
        "tool_calls": [
            {
                "tool_name": "query_logistics",
                "arguments": {
                    "order_id": "A002"
                },
            }
        ],
        "task_status": "success",
    }

    result = evaluator.evaluate_case(
        test_case,
        actual_result
    )

    assert result["tool_selection"]["passed"] is True

    assert result["parameter_accuracy"]["passed"] is False

    assert result["passed"] is False


def test_task_not_completed(
    evaluator,
    test_case
):
    """
    工具选择和参数正确，但任务没有完成。
    """

    actual_result = {
        "tool_calls": [
            {
                "tool_name": "query_logistics",
                "arguments": {
                    "order_id": "A001"
                },
            }
        ],
        "task_status": "failed",
    }

    result = evaluator.evaluate_case(
        test_case,
        actual_result
    )

    assert result["tool_selection"]["passed"] is True

    assert result["parameter_accuracy"]["passed"] is True

    assert result["task_completion"]["passed"] is False

    assert result["passed"] is False


def test_no_tool_required(evaluator):
    """
    普通问候不需要调用工具。
    """

    case = {
        "case_id": "AGENT005",
        "scenario": "普通问候",
        "expected_tools": [],
        "expected_params": {},
        "expected_task_status": "success",
    }

    actual_result = {
        "tool_calls": [],
        "task_status": "success",
    }

    result = evaluator.evaluate_case(
        case,
        actual_result
    )

    assert result["passed"] is True


def test_multiple_tool_calls(evaluator):
    """
    多工具调用需要检查调用顺序和参数。
    """

    case = {
        "case_id": "AGENT006",
        "scenario": "先查询订单再查询物流",
        "expected_tools": [
            "query_order",
            "query_logistics",
        ],
        "expected_params": {
            "query_order": {
                "order_id": "A001"
            },
            "query_logistics": {
                "order_id": "A001"
            },
        },
        "expected_task_status": "success",
    }

    actual_result = {
        "tool_calls": [
            {
                "tool_name": "query_order",
                "arguments": {
                    "order_id": "A001"
                },
            },
            {
                "tool_name": "query_logistics",
                "arguments": {
                    "order_id": "A001"
                },
            },
        ],
        "task_status": "success",
    }

    result = evaluator.evaluate_case(
        case,
        actual_result
    )

    assert result["passed"] is True


def test_batch_evaluation(evaluator):
    """
    批量评估并统计指标。
    """

    cases = [
        {
            "case_id": "AGENT001",
            "scenario": "查询物流",
            "expected_tools": ["query_logistics"],
            "expected_params": {
                "query_logistics": {
                    "order_id": "A001"
                }
            },
            "expected_task_status": "success",
        },
        {
            "case_id": "AGENT002",
            "scenario": "查询订单",
            "expected_tools": ["query_order"],
            "expected_params": {
                "query_order": {
                    "order_id": "A002"
                }
            },
            "expected_task_status": "success",
        },
    ]

    actual_results = [
        {
            "tool_calls": [
                {
                    "tool_name": "query_logistics",
                    "arguments": {
                        "order_id": "A001"
                    },
                }
            ],
            "task_status": "success",
        },
        {
            "tool_calls": [
                {
                    "tool_name": "query_order",
                    "arguments": {
                        "order_id": "A999"
                    },
                }
            ],
            "task_status": "success",
        },
    ]

    result = evaluator.evaluate_batch(
        cases,
        actual_results
    )

    assert result["total"] == 2

    assert result["passed"] == 1

    assert result["failed"] == 1

    assert result["pass_rate"] == 50.0

    assert result["tool_selection_accuracy"] == 100.0

    assert result["parameter_accuracy"] == 50.0

    assert result["task_completion_rate"] == 100.0


def test_batch_length_mismatch(evaluator):
    """
    用例和执行结果数量不一致时拒绝评估。
    """

    with pytest.raises(
        ValueError,
        match="数量与实际结果数量不一致"
    ):
        evaluator.evaluate_batch(
            [
                {
                    "case_id": "AGENT001",
                    "expected_tools": [],
                    "expected_params": {},
                    "expected_task_status": "success",
                }
            ],
            []
        )


def test_invalid_tool_calls_rejected(
    evaluator,
    test_case
):
    """
    非法工具调用数据必须被拒绝。
    """

    actual_result = {
        "tool_calls": [
            {
                "tool_name": "query_logistics",
                "arguments": "A001",
            }
        ],
        "task_status": "success",
    }

    with pytest.raises(
        ValueError,
        match="arguments 必须是 object"
    ):
        evaluator.evaluate_case(
            test_case,
            actual_result
        )