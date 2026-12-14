
import json
from pathlib import Path
from typing import Any

from agent.mcp_agent import MCPAgent
from client.llm_client import LLMClient
from client.mcp_client import MCPClient
from config.settings import get_settings
from evaluation.agent_evaluator import AgentEvaluator
from evaluation.html_report import HTMLReportGenerator
from evaluation.regression_workflow import RegressionWorkflow
from evaluation.test_case_loader import TestCaseLoader
from evaluation.trace_recorder import TraceRecorder


class ContextualTraceRecorder(TraceRecorder):
    """为每条用例注入独立的 Trace 上下文。"""

    def __init__(
        self,
        case_id: str,
        dataset_version: str,
        model_name: str,
    ):
        super().__init__(
            trace_dir="logs/traces",
            auto_save=True,
        )
        self.case_id = case_id
        self.dataset_version = dataset_version
        self.model_name = model_name

    def start_trace(
        self,
        case_id=None,
        dataset_version=None,
        model_name=None,
        user_input=None,
    ):
        return super().start_trace(
            case_id=self.case_id,
            dataset_version=self.dataset_version,
            model_name=self.model_name,
            user_input=user_input,
        )


class RealAgentE2ERunner:
    """真实 MCP Agent 端到端质量评估执行器。"""

    BUSINESS_FAILURE_KEYWORDS = (
        "不存在",
        "未找到",
        "没有找到",
        "订单不存在",
        "订单未找到",
        "not found",
        "does not exist",
    )

    def __init__(self):
        self.settings = get_settings()
        self.loader = TestCaseLoader(
            "data/agent_test_cases.json"
        )
        self.evaluator = AgentEvaluator()
        self.regression_workflow = RegressionWorkflow()

    @staticmethod
    def _parse_arguments(raw_arguments: Any) -> dict:
        if isinstance(raw_arguments, dict):
            return raw_arguments

        if isinstance(raw_arguments, str):
            parsed = json.loads(raw_arguments)
            if isinstance(parsed, dict):
                return parsed

        raise ValueError("工具 arguments 必须是 JSON 对象")

    @staticmethod
    def _result_to_text(value: Any) -> str:
        if isinstance(value, dict):
            return " ".join(
                RealAgentE2ERunner._result_to_text(item)
                for item in value.values()
            )

        if isinstance(value, (list, tuple)):
            return " ".join(
                RealAgentE2ERunner._result_to_text(item)
                for item in value
            )

        return str(value)

    def _is_business_failure(
        self,
        test_case: dict,
        execution_history: list,
    ) -> bool:
        if test_case.get("expected_task_status") != "business_failure":
            return False

        for item in execution_history:
            result_text = self._result_to_text(
                item.get("result", {})
            ).lower()

            if any(
                keyword.lower() in result_text
                for keyword in self.BUSINESS_FAILURE_KEYWORDS
            ):
                return True

        return False

    @staticmethod
    def _has_execution_error(execution_history: list) -> bool:
        for item in execution_history:
            result = item.get("result", {})

            if not isinstance(result, dict):
                continue

            if result.get("execution_error") is True:
                return True

            if result.get("error_type") in {
                "timeout",
                "connection",
                "protocol",
                "transport",
                "server",
            }:
                return True

        return False

    def _build_actual_result(
        self,
        test_case: dict,
        agent_result: dict,
    ) -> dict:
        """
        转换为 AgentEvaluator 所需的数据结构：

        actual_tools: 工具调用顺序
        actual_params: 每个工具对应的参数列表
        task_status: 业务任务状态
        """

        execution_history = agent_result.get(
            "execution_history", []
        )

        actual_tools = []
        actual_params = {}

        for item in execution_history:
            tool_name = item.get("tool_name")
            if not tool_name:
                continue

            actual_tools.append(tool_name)

            try:
                arguments = self._parse_arguments(
                    item.get("arguments", {})
                )
            except (TypeError, ValueError, json.JSONDecodeError):
                arguments = {
                    "__invalid_arguments__": str(
                        item.get("arguments")
                    )
                }

            actual_params.setdefault(tool_name, []).append(
                arguments
            )

        if self._is_business_failure(
            test_case,
            execution_history,
        ):
            task_status = "business_failure"

        elif (
            not agent_result.get("success", False)
            or self._has_execution_error(execution_history)
        ):
            task_status = "execution_failure"

        else:
            task_status = "success"

        return {
            "actual_tools": actual_tools,
            "actual_params": actual_params,
            "task_status": task_status,
        }

    @staticmethod
    def _save_evaluation_artifact(
        evaluation_result: dict,
        version: dict,
    ) -> Path:
        """保存当前评估结果，供后续分析和追溯。"""

        output_path = Path(
            "reports/day19_evaluation_result.json"
        )
        output_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        artifact = {
            "version": version,
            "evaluation_result": evaluation_result,
        }

        output_path.write_text(
            json.dumps(
                artifact,
                ensure_ascii=False,
                indent=4,
            ),
            encoding="utf-8",
        )

        return output_path

    async def run(self) -> dict:
        dataset = self.loader.load()
        test_cases = dataset["cases"]
        dataset_version = dataset["version"]

        mcp_client = MCPClient()
        await mcp_client.connect()

        actual_results = []
        trace_records = []

        try:
            llm_client = LLMClient(
                settings=self.settings
            )

            for test_case in test_cases:
                case_id = test_case["id"]

                print(f"\n开始执行：{case_id}")
                print(f"测试问题：{test_case['user_input']}")

                trace_recorder = ContextualTraceRecorder(
                    case_id=case_id,
                    dataset_version=dataset_version,
                    model_name=self.settings.llm_model,
                )

                agent = MCPAgent(
                    llm_client=llm_client,
                    mcp_client=mcp_client,
                    settings=self.settings,
                    trace_recorder=trace_recorder,
                )

                try:
                    agent_result = await agent.run(
                        test_case["user_input"]
                    )

                    actual_result = self._build_actual_result(
                        test_case,
                        agent_result,
                    )

                    actual_results.append(actual_result)

                    trace = trace_recorder.get_trace()
                    if trace:
                        trace_records.append(trace)

                    print(
                        f"实际工具：{actual_result['actual_tools']}"
                    )
                    print(
                        f"实际参数：{actual_result['actual_params']}"
                    )
                    print(
                        f"任务状态：{actual_result['task_status']}"
                    )

                except Exception as exc:
                    print(
                        f"{case_id} 执行异常："
                        f"{type(exc).__name__}: {exc}"
                    )

                    actual_results.append({
                        "actual_tools": [],
                        "actual_params": {},
                        "task_status": "execution_failure",
                    })

                    trace = trace_recorder.get_trace()
                    if trace:
                        trace_records.append(trace)

        finally:
            await mcp_client.close()

        evaluation_result = self.evaluator.evaluate_batch(
            test_cases=test_cases,
            actual_results=actual_results,
        )

        current_version = {
            "model_version": self.settings.llm_model,
            "prompt_version": "prompt-v1",
            "agent_version": "agent-v1",
            "dataset_version": dataset_version,
        }

        regression_workflow_result = (
            self.regression_workflow.process(
                current_result=evaluation_result,
                current_version=current_version,
                update_baseline=False,
            )
        )

        regression_result = regression_workflow_result[
            "regression_result"
        ]

        artifact_path = self._save_evaluation_artifact(
            evaluation_result,
            current_version,
        )

        report_generator = HTMLReportGenerator(
            output_path="reports/day19_real_evaluation.html"
        )

        report_path = report_generator.generate(
            test_results=[],
            trace_records=trace_records,
            evaluation_result=evaluation_result,
            regression_result=regression_result,
            environment={
                "execution_mode": "real_mcp_agent",
                **current_version,
                "baseline_message": regression_workflow_result[
                    "message"
                ],
            },
        )

        print("\n========== Day19 真实评估完成 ==========")
        print(f"用例总数：{evaluation_result['total']}")
        print(f"通过数量：{evaluation_result['passed']}")
        print(f"失败数量：{evaluation_result['failed']}")
        print(
            f"通过率：{evaluation_result['pass_rate']:.2f}%"
        )
        print(
            f"基线状态：{regression_workflow_result['message']}"
        )
        print(f"评估数据：{artifact_path}")
        print(f"HTML 报告：{report_path}")

        return {
            "evaluation": evaluation_result,
            "regression": regression_result,
            "trace_records": trace_records,
            "report_path": str(report_path),
        }
