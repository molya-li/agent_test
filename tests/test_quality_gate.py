
import pytest

from config.quality_gate import evaluate_quality_gate


def test_quality_gate_pass():
    """所有质量指标满足要求，应允许通过。"""

    result = evaluate_quality_gate(
        evaluation_result={
            "total": 100,
            "passed": 98,
            "failed": 2,
        }
    )

    assert result["status"] == "PASS"
    assert result["passed"] is True
    assert result["pass_rate"] == 0.98


def test_quality_gate_blocks_low_pass_rate():
    """通过率不足，应阻断发布。"""

    result = evaluate_quality_gate(
        evaluation_result={
            "total": 100,
            "passed": 90,
            "failed": 10,
        }
    )

    assert result["status"] == "BLOCK"
    assert any(
        "通过率不足" in reason
        for reason in result["reasons"]
    )


def test_quality_gate_blocks_security_failure():
    """出现安全测试失败，应阻断发布。"""

    result = evaluate_quality_gate(
        evaluation_result={
            "total": 100,
            "passed": 99,
            "failed": 1,
        },
        security_failures=1,
    )

    assert result["status"] == "BLOCK"


def test_quality_gate_blocks_critical_failure():
    """关键业务失败，即使通过率很高也应阻断。"""

    result = evaluate_quality_gate(
        evaluation_result={
            "total": 100,
            "passed": 99,
            "failed": 1,
        },
        critical_failures=1,
    )

    assert result["status"] == "BLOCK"


def test_quality_gate_blocks_regression_defect():
    """出现回归缺陷，应阻断发布。"""

    result = evaluate_quality_gate(
        evaluation_result={
            "total": 100,
            "passed": 99,
            "failed": 1,
        },
        regression_defects=1,
    )

    assert result["status"] == "BLOCK"


def test_quality_gate_blocks_empty_dataset():
    """没有执行任何测试，不能默认通过。"""

    result = evaluate_quality_gate(
        evaluation_result={
            "total": 0,
            "passed": 0,
            "failed": 0,
        }
    )

    assert result["status"] == "BLOCK"


def test_quality_gate_blocks_inconsistent_counts():
    """测试总数与通过、失败数量不一致，应阻断。"""

    result = evaluate_quality_gate(
        evaluation_result={
            "total": 100,
            "passed": 95,
            "failed": 3,
        }
    )

    assert result["status"] == "BLOCK"


@pytest.mark.parametrize(
    "evaluation_result",
    [
        {"total": -1, "passed": 0, "failed": 0},
        {"total": 10, "passed": -1, "failed": 11},
        {"total": 10, "passed": 10, "failed": -1},
    ],
)
def test_quality_gate_rejects_negative_counts(evaluation_result):
    """不允许出现负数测试统计。"""

    with pytest.raises(ValueError, match="不能为负数"):
        evaluate_quality_gate(evaluation_result)


def test_quality_gate_rejects_non_integer_counts():
    """不允许出现非整数测试数量。"""

    with pytest.raises(ValueError, match="必须是整数"):
        evaluate_quality_gate(
            {
                "total": 10,
                "passed": 9.5,
                "failed": 0.5,
            }
        )
