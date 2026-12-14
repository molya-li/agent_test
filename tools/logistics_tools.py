
import sqlite3

from tools.database import get_connection
from tools.schemas import LogisticsQueryInput, ToolResult


def query_logistics(params: LogisticsQueryInput) -> ToolResult:
    """
    根据订单编号查询物流信息。
    """

    try:
        with get_connection() as connection:

            row = connection.execute(
                """
                SELECT
                    order_id,
                    company,
                    tracking_no,
                    logistics_status
                FROM logistics
                WHERE order_id = ?
                """,
                (params.order_id,),
            ).fetchone()

        if row is None:
            return ToolResult(
                tool_name="query_logistics",
                success=False,
                error=f"没有找到订单对应的物流信息：{params.order_id}",
            )

        return ToolResult(
            tool_name="query_logistics",
            success=True,
            data=dict(row),
        )

    except sqlite3.Error as exc:
        return ToolResult(
            tool_name="query_logistics",
            success=False,
            error=f"物流查询数据库异常：{exc}",
        )
