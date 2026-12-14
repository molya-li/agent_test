
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ToolInputBase(BaseModel):
    """所有工具参数模型的公共配置。"""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


class OrderQueryInput(ToolInputBase):
    """订单查询参数。"""

    order_id: str = Field(
        ...,
        min_length=1,
        max_length=32,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="订单编号，例如 A001",
    )


class LogisticsQueryInput(ToolInputBase):
    """物流查询参数。"""

    order_id: str = Field(
        ...,
        min_length=1,
        max_length=32,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="订单编号，例如 A001",
    )


class RefundQueryInput(ToolInputBase):
    """退款查询参数。"""

    order_id: str = Field(
        ...,
        min_length=1,
        max_length=32,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="订单编号，例如 A001",
    )


class ToolResult(BaseModel):
    """统一工具执行结果。"""

    model_config = ConfigDict(extra="forbid")

    tool_name: str
    success: bool
    data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
