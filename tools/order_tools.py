
import sqlite3

from tools.database import get_connection
from tools.schemas import OrderQueryInput, ToolResult


def query_order(params: OrderQueryInput) -> ToolResult:
    """
    根据订单编号查询订单信息。
    """

    try:
        with get_connection() as connection:

            row = connection.execute(
                """
                SELECT
                    order_id,
                    product_name,
                    amount,
                    order_status
                FROM orders
                WHERE order_id = ?
                """,
                (params.order_id,),
            ).fetchone()

        if row is None:
            return ToolResult(
                tool_name="query_order",
                success=False,
                error=f"订单不存在：{params.order_id}",
            )

        return ToolResult(
            tool_name="query_order",
            success=True,
            data=dict(row),
        )

    except sqlite3.Error as exc:
        return ToolResult(
            tool_name="query_order",
            success=False,
            error=f"订单查询数据库异常：{exc}",
        )
