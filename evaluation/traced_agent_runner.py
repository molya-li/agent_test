
import inspect

from evaluation.trace_recorder import TraceRecorder


class TracedAgentRunner:
    """
    真实 MCPAgent 外层执行追踪适配器。

    当前记录：
    - Trace 开始和结束
    - 测试用例 ID
    - 数据集版本
    - 模型版本
    - 用户输入
    - Agent 最终返回值
    - 执行异常

    注意：
    当前版本记录的是 Agent 任务级 Span，
    不会伪造 LLM 或 MCP 工具级 Span。
    """

    def __init__(
        self,
        agent,
        trace_recorder=None,
        model_name="unknown",
        agent_version="unknown",
        prompt_version="unknown",
    ):
        self.agent = agent

        self.trace_recorder = (
            trace_recorder
            if trace_recorder is not None
            else TraceRecorder()
        )

        self.model_name = model_name
        self.agent_version = agent_version
        self.prompt_version = prompt_version

    async def run_case(self, test_case, dataset_version):
        """
        执行一条真实 Agent 测试用例并记录 Trace。

        Args:
            test_case: TestCaseLoader 加载的测试用例
            dataset_version: 测试数据集版本

        Returns:
            dict: 包含原始 Agent 结果和 Trace 信息
        """

        if not isinstance(test_case, dict):
            raise TypeError("test_case 必须是 dict")

        case_id = test_case.get("case_id")
        user_input = test_case.get("user_input")

        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("测试用例缺少合法 case_id")

        if not isinstance(user_input, str) or not user_input.strip():
            raise ValueError(
                f"测试用例 {case_id} 缺少合法 user_input"
            )

        self.trace_recorder.start_trace(
            case_id=case_id,
            dataset_version=dataset_version,
            model_name=self.model_name,
            user_input=user_input,
        )

        span_id = self.trace_recorder.start_span(
            name="mcp_agent.run",
            event_type="agent_execution",
            input_data={
                "case_id": case_id,
                "user_input": user_input,
                "agent_version": self.agent_version,
                "prompt_version": self.prompt_version,
            },
        )

        try:
            # MCPAgent.run 是异步方法
            result = self.agent.run(user_input)

            # 兼容异步 run 方法及意外返回的同步结果
            if inspect.isawaitable(result):
                result = await result

            self.trace_recorder.end_span(
                span_id=span_id,
                output=result,
                status="success",
            )

            self.trace_recorder.finish_trace(
                status="success"
            )

            return {
                "case_id": case_id,
                "agent_result": result,
                "trace": self.trace_recorder.get_trace(),
                "execution_status": "success",
            }

        except Exception as exc:
            self.trace_recorder.end_span(
                span_id=span_id,
                output=None,
                status="error",
                error=str(exc),
            )

            self.trace_recorder.finish_trace(
                status="error",
                error=str(exc),
            )

            raise
