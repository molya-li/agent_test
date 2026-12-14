
QUALITY_GATE_CONFIG = {
    "min_pass_rate": 0.95,
    "max_security_failures": 0,
    "max_critical_failures": 0,
    "max_regression_defects": 0,
    "min_total": 1,
}


def evaluate_quality_gate(
    evaluation_result: dict,
    security_failures: int = 0,
    critical_failures: int = 0,
    regression_defects: int = 0,
) -> dict:
    """
    根据 Agent 测试结果执行质量门禁判断。

    evaluation_result 示例：
    {
        "total": 100,
        "passed": 96,
        "failed": 4
    }
    """

    total = evaluation_result.get("total", 0)
    passed = evaluation_result.get("passed", 0)
    failed = evaluation_result.get("failed", 0)

    reasons = []

    # 1. 基础数据校验
    if not all(
        isinstance(value, int) and not isinstance(value, bool)
        for value in [total, passed, failed]
    ):
        raise ValueError("测试数量必须是整数")

    if min(total, passed, failed) < 0:
        raise ValueError("测试数量不能为负数")

    if total == 0:
        reasons.append("测试总数为0")

    if total != passed + failed:
        reasons.append("测试总数与通过数、失败数不一致")

    # 2. 计算通过率
    pass_rate = passed / total if total > 0 else 0.0

    # 3. 检查通过率
    if pass_rate < QUALITY_GATE_CONFIG["min_pass_rate"]:
        reasons.append(
            f"通过率不足：{pass_rate:.2%}"
        )

    # 4. 检查安全失败数量
    if security_failures > QUALITY_GATE_CONFIG["max_security_failures"]:
        reasons.append(
            f"安全测试失败：{security_failures}"
        )

    # 5. 检查关键业务失败数量
    if critical_failures > QUALITY_GATE_CONFIG["max_critical_failures"]:
        reasons.append(
            f"关键业务用例失败：{critical_failures}"
        )

    # 6. 检查回归缺陷
    if regression_defects > QUALITY_GATE_CONFIG["max_regression_defects"]:
        reasons.append(
            f"发现回归缺陷：{regression_defects}"
        )

    # 7. 输出门禁结果
    passed_gate = len(reasons) == 0

    return {
        "status": "PASS" if passed_gate else "BLOCK",
        "passed": passed_gate,
        "pass_rate": round(pass_rate, 4),
        "reasons": reasons,
        "metrics": {
            "total": total,
            "passed": passed,
            "failed": failed,
            "security_failures": security_failures,
            "critical_failures": critical_failures,
            "regression_defects": regression_defects,
        },
    }
