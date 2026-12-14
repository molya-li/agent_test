import json

import pytest

from evaluation.trace_recorder import TraceRecorder


def test_complete_trace(tmp_path):
    """
    测试完整 Agent 执行链路。
    """

    recorder = TraceRecorder(
        trace_dir=tmp_path
    )

    trace_id = recorder.start_trace(
        case_id="AGENT001",
        dataset_version="1.0.0",
        model_name="test-model",
        user_input="查询订单 A001 的物流信息",
    )

    # 1. Agent 开始执行
    agent_span = recorder.start_span(
        name="agent.run",
        event_type="agent",
        input_data={
            "user_input": "查询订单 A001 的物流信息"
        },
    )

    # 2. LLM 决策
    llm_span = recorder.start_span(
        name="llm.chat",
        event_type="llm",
        parent_span_id=agent_span,
        input_data={
            "model": "test-model"
        },
    )

    recorder.end_span(
        llm_span,
        output={
            "selected_tool": "query_logistics",
            "arguments": {
                "order_id": "A001"
            },
        },
    )

    # 3. MCP 工具调用
    mcp_span = recorder.start_span(
        name="mcp.call_tool",
        event_type="tool",
        parent_span_id=agent_span,
        input_data={
            "tool_name": "query_logistics",
            "arguments": {
                "order_id": "A001"
            },
        },
    )

    recorder.add_event(
        mcp_span,
        event_name="tool_execution_started",
        event_data={
            "tool_name": "query_logistics"
        },
    )

    recorder.end_span(
        mcp_span,
        output={
            "success": True,
            "tracking_no": "SF100001",
        },
    )

    # 4. Agent 最终回答
    answer_span = recorder.start_span(
        name="agent.final_answer",
        event_type="agent",
        parent_span_id=agent_span,
    )

    recorder.end_span(
        answer_span,
        output={
            "answer": "订单 A001 的物流单号是 SF100001"
        },
    )

    recorder.end_span(
        agent_span,
        output={
            "task_status": "success"
        },
    )

    result = recorder.finish_trace()

    # 验证 Trace
    assert result["trace_id"] == trace_id

    assert result["status"] == "success"

    assert result["case_id"] == "AGENT001"

    assert len(result["spans"]) == 4

    assert result["duration_ms"] >= 0

    # 验证文件
    trace_file = (
        tmp_path
        / f"{trace_id}.json"
    )

    assert trace_file.exists()

    saved_data = json.loads(
        trace_file.read_text(
            encoding="utf-8"
        )
    )

    assert saved_data["trace_id"] == trace_id


def test_trace_failed(tmp_path):
    """
    测试失败 Trace。
    """

    recorder = TraceRecorder(
        trace_dir=tmp_path
    )

    recorder.start_trace(
        case_id="AGENT002",
        user_input="查询订单 A001",
    )

    span_id = recorder.start_span(
        name="llm.chat",
        event_type="llm",
    )

    recorder.end_span(
        span_id,
        status="failed",
        error="LLM 请求超时",
    )

    result = recorder.finish_trace(
        status="failed",
        error="Agent 执行失败",
    )

    assert result["status"] == "failed"

    assert result["error"] == "Agent 执行失败"

    assert result["spans"][0]["status"] == "failed"

    assert result["spans"][0]["error"] == "LLM 请求超时"


def test_parent_span_must_exist(tmp_path):
    """
    不允许使用不存在的父 Span。
    """

    recorder = TraceRecorder(
        trace_dir=tmp_path
    )

    recorder.start_trace()

    with pytest.raises(
        ValueError,
        match="父 Span 不存在"
    ):
        recorder.start_span(
            name="mcp.call_tool",
            event_type="tool",
            parent_span_id="invalid-parent",
        )


def test_unfinished_span_cannot_finish_trace(tmp_path):
    """
    不允许存在未结束的 Span 就结束 Trace。
    """

    recorder = TraceRecorder(
        trace_dir=tmp_path
    )

    recorder.start_trace()

    recorder.start_span(
        name="agent.run",
        event_type="agent",
    )

    with pytest.raises(
        RuntimeError,
        match="仍有未结束的 Span"
    ):
        recorder.finish_trace()


def test_duplicate_trace_start_rejected(tmp_path):
    """
    当前 Trace 未结束时不允许重复启动。
    """

    recorder = TraceRecorder(
        trace_dir=tmp_path
    )

    recorder.start_trace()

    with pytest.raises(
        RuntimeError,
        match="当前 Trace 尚未结束"
    ):
        recorder.start_trace()


def test_duplicate_span_end_rejected(tmp_path):
    """
    不允许重复结束同一个 Span。
    """

    recorder = TraceRecorder(
        trace_dir=tmp_path
    )

    recorder.start_trace()

    span_id = recorder.start_span(
        name="agent.run",
        event_type="agent",
    )

    recorder.end_span(span_id)

    with pytest.raises(
        RuntimeError,
        match="Span 已经结束"
    ):
        recorder.end_span(span_id)