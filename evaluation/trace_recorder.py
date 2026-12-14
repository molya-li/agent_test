import json
import time
import uuid

from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_TRACE_DIR = PROJECT_ROOT / "logs" / "traces"


def utc_now():
    """
    获取 UTC 时间。
    """

    return datetime.now(timezone.utc).isoformat()


def generate_id():
    """
    生成唯一 ID。
    """

    return uuid.uuid4().hex


def safe_value(value: Any):
    """
    将对象转换为可序列化的数据。
    """

    if value is None:
        return None

    if isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, dict):
        return {
            str(key): safe_value(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            safe_value(item)
            for item in value
        ]

    return str(value)


class TraceRecorder:
    """
    Agent 全链路 Trace 记录器。
    """

    def __init__(
        self,
        trace_dir=None,
        auto_save=True,
    ):
        self.trace_dir = Path(
            trace_dir or DEFAULT_TRACE_DIR
        )

        self.auto_save = auto_save

        self.trace = None

        self._span_map = {}

        self._active = False

    def start_trace(
        self,
        case_id=None,
        dataset_version=None,
        model_name=None,
        user_input=None,
    ):
        """
        创建一次新的 Trace。
        """

        if self._active:
            raise RuntimeError(
                "当前 Trace 尚未结束，不能重复启动"
            )

        trace_id = generate_id()

        self.trace = {
            "trace_id": trace_id,
            "case_id": case_id,
            "dataset_version": dataset_version,
            "model_name": model_name,
            "user_input": safe_value(user_input),
            "started_at": utc_now(),
            "ended_at": None,
            "duration_ms": None,
            "status": "running",
            "spans": [],
        }

        self._span_map = {}

        self._start_monotonic = time.perf_counter()

        self._active = True

        return trace_id

    def start_span(
        self,
        name,
        event_type,
        parent_span_id=None,
        input_data=None,
    ):
        """
        创建一个执行节点。
        """

        self._ensure_active()

        if parent_span_id is not None:
            if parent_span_id not in self._span_map:
                raise ValueError(
                    f"父 Span 不存在：{parent_span_id}"
                )

        span_id = generate_id()

        span = {
            "span_id": span_id,
            "parent_span_id": parent_span_id,
            "name": name,
            "event_type": event_type,
            "started_at": utc_now(),
            "ended_at": None,
            "duration_ms": None,
            "status": "running",
            "input": safe_value(input_data),
            "output": None,
            "error": None,
        }

        span["_start_monotonic"] = time.perf_counter()

        self.trace["spans"].append(span)

        self._span_map[span_id] = span

        return span_id

    def end_span(
        self,
        span_id,
        output=None,
        status="success",
        error=None,
    ):
        """
        结束执行节点。
        """

        self._ensure_active()

        span = self._get_span(span_id)

        if span["status"] != "running":
            raise RuntimeError(
                f"Span 已经结束：{span_id}"
            )

        if status not in {
                "running",
                "success",
                "failed",
                "error",
                "skipped",
        }:
            raise ValueError(
                f"非法 Span 状态：{status}"
            )

        span["ended_at"] = utc_now()

        span["duration_ms"] = round(
            (
                time.perf_counter()
                - span["_start_monotonic"]
            ) * 1000,
            3,
        )

        span["output"] = safe_value(output)

        span["error"] = safe_value(error)

        span["status"] = status

        del span["_start_monotonic"]

    def add_event(
        self,
        span_id,
        event_name,
        event_data=None,
    ):
        """
        在某个 Span 下记录执行事件。
        """

        self._ensure_active()

        span = self._get_span(span_id)

        if span["status"] != "running":
            raise RuntimeError(
                "不能向已经结束的 Span 添加事件"
            )

        if "events" not in span:
            span["events"] = []

        span["events"].append({
            "event_id": generate_id(),
            "event_name": event_name,
            "timestamp": utc_now(),
            "data": safe_value(event_data),
        })

    def finish_trace(
        self,
        status="success",
        error=None,
    ):
        """
        结束 Trace 并保存记录。
        """

        self._ensure_active()

        if status not in {
                "success",
                "failed",
                "error",
        }:
            raise ValueError(
                f"非法 Trace 状态：{status}"
            )

        unfinished_spans = [
            span["span_id"]
            for span in self.trace["spans"]
            if span["status"] == "running"
        ]

        if unfinished_spans:
            raise RuntimeError(
                f"仍有未结束的 Span：{unfinished_spans}"
            )

        self.trace["ended_at"] = utc_now()

        self.trace["duration_ms"] = round(
            (
                time.perf_counter()
                - self._start_monotonic
            ) * 1000,
            3,
        )

        self.trace["status"] = status

        self.trace["error"] = safe_value(error)

        self._active = False

        if self.auto_save:
            self.save()

        return self.get_trace()

    def get_trace(self):
        """
        获取 Trace 副本。
        """

        if self.trace is None:
            return None

        return json.loads(
            json.dumps(
                self.trace,
                ensure_ascii=False,
            )
        )

    def save(self):
        """
        保存为独立 JSON Trace 文件。
        """

        if self.trace is None:
            raise RuntimeError(
                "没有可以保存的 Trace"
            )

        self.trace_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        file_path = (
            self.trace_dir
            / f"{self.trace['trace_id']}.json"
        )

        with file_path.open(
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                self.get_trace(),
                file,
                ensure_ascii=False,
                indent=2,
            )

        return file_path

    def _get_span(self, span_id):
        span = self._span_map.get(span_id)

        if span is None:
            raise ValueError(
                f"Span 不存在：{span_id}"
            )

        return span

    def _ensure_active(self):
        if not self._active or self.trace is None:
            raise RuntimeError(
                "当前没有正在执行的 Trace"
            )