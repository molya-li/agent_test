
import sqlite3

from tools.database import get_connection
from tools.schemas import RefundQueryInput, ToolResult


def query_refund(params: RefundQueryInput) -> ToolResult:
    """
    根据订单编号查询退款信息。
    """

    try:
        with get_connection() as connection:

            row = connection.execute(
                """
                SELECT
                    order_id,
                    refund_amount,
                    refund_status
                FROM refunds
                WHERE order_id = ?
                """,
                (params.order_id,),
            ).fetchone()

        if row is None:
            return ToolResult(
                tool_name="query_refund",
                success=False,
                error=f"没有找到订单对应的退款记录：{params.order_id}",
            )

        return ToolResult(
            tool_name="query_refund",
            success=True,
            data=dict(row),
        )

    except sqlite3.Error as exc:
        return ToolResult(
            tool_name="query_refund",
            success=False,
            error=f"退款查询数据库异常：{exc}",
        )
