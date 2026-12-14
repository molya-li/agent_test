
import pytest

from evaluation.trace_recorder import TraceRecorder
from evaluation.traced_agent_runner import TracedAgentRunner


class FakeMCPAgent:
    """仅用于验证 Trace 适配器的测试 Agent。"""

    async def run(self, user_input):
        return {
            "success": True,
            "answer": f"已处理：{user_input}",
        }


class FailedMCPAgent:
    """模拟 Agent 执行异常。"""

    async def run(self, user_input):
        raise RuntimeError("模拟 Agent 连接失败")


@pytest.mark.asyncio
async def test_traced_agent_success():
    recorder = TraceRecorder(auto_save=False)

    runner = TracedAgentRunner(
        agent=FakeMCPAgent(),
        trace_recorder=recorder,
        model_name="test-model",
        agent_version="1.0",
        prompt_version="1.0",
    )

    test_case = {
        "case_id": "AGENT001",
        "user_input": "查询 A001 订单物流",
    }

    result = await runner.run_case(
        test_case=test_case,
        dataset_version="1.0.0",
    )

    assert result["case_id"] == "AGENT001"
    assert result["execution_status"] == "success"
    assert result["agent_result"]["success"] is True
    assert result["trace"] is not None


@pytest.mark.asyncio
async def test_traced_agent_exception():
    recorder = TraceRecorder(auto_save=False)

    runner = TracedAgentRunner(
        agent=FailedMCPAgent(),
        trace_recorder=recorder,
    )

    test_case = {
        "case_id": "AGENT002",
        "user_input": "查询 A002 订单",
    }

    with pytest.raises(
        RuntimeError,
        match="模拟 Agent 连接失败",
    ):
        await runner.run_case(
            test_case=test_case,
            dataset_version="1.0.0",
        )

    trace = recorder.get_trace()

    assert trace is not None


@pytest.mark.asyncio
async def test_invalid_test_case():
    recorder = TraceRecorder(auto_save=False)

    runner = TracedAgentRunner(
        agent=FakeMCPAgent(),
        trace_recorder=recorder,
    )

    with pytest.raises(ValueError):
        await runner.run_case(
            test_case={
                "case_id": "AGENT003",
                "user_input": "",
            },
            dataset_version="1.0.0",
        )
