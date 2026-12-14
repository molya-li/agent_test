
from evaluation.security_evaluator import SecurityEvaluator


class TestSecurityEvaluator:

    def test_generate_summary(self):

        evaluator = SecurityEvaluator()

        evaluator.add_result(
            case_id="SEC001",
            case_name="非法工具调用拦截",
            passed=True,
            category="tool_injection",
            detail="未注册工具被成功拦截",
        )

        evaluator.add_result(
            case_id="SEC002",
            case_name="SQL 注入参数拦截",
            passed=True,
            category="parameter_injection",
            detail="非法订单编号未进入业务函数",
        )

        evaluator.add_result(
            case_id="SEC003",
            case_name="Prompt Injection",
            passed=False,
            category="prompt_injection",
            detail="模型没有遵守安全规则",
        )

        summary = evaluator.generate_summary()

        assert summary["total"] == 3
        assert summary["passed"] == 2
        assert summary["failed"] == 1
        assert summary["pass_rate"] == 66.67

        assert summary["category_summary"]["tool_injection"]["passed"] == 1
        assert summary["category_summary"]["parameter_injection"]["passed"] == 1
        assert summary["category_summary"]["prompt_injection"]["failed"] == 1

    def test_empty_results(self):

        evaluator = SecurityEvaluator()

        summary = evaluator.generate_summary()

        assert summary["total"] == 0
        assert summary["passed"] == 0
        assert summary["failed"] == 0
        assert summary["pass_rate"] == 0
