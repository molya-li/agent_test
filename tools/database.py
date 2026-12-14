
import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "data" / "agent_test.db"


def get_connection():
    """创建数据库连接。"""

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=10,
    )

    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():
    """初始化业务数据表和基础测试数据。"""

    with get_connection() as connection:

        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                product_name TEXT NOT NULL,
                amount REAL NOT NULL,
                order_status TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS logistics (
                order_id TEXT PRIMARY KEY,
                company TEXT NOT NULL,
                tracking_no TEXT NOT NULL,
                logistics_status TEXT NOT NULL,
                FOREIGN KEY(order_id) REFERENCES orders(order_id)
            );

            CREATE TABLE IF NOT EXISTS refunds (
                order_id TEXT PRIMARY KEY,
                refund_amount REAL NOT NULL,
                refund_status TEXT NOT NULL,
                FOREIGN KEY(order_id) REFERENCES orders(order_id)
            );
            """
        )

        connection.executemany(
            """
            INSERT OR IGNORE INTO orders
            (order_id, product_name, amount, order_status)
            VALUES (?, ?, ?, ?)
            """,
            [
                ("A001", "无线蓝牙耳机", 199.00, "已发货"),
                ("A002", "机械键盘", 399.00, "已完成"),
                ("A003", "无线鼠标", 99.00, "退款处理中"),
            ],
        )

        connection.executemany(
            """
            INSERT OR IGNORE INTO logistics
            (order_id, company, tracking_no, logistics_status)
            VALUES (?, ?, ?, ?)
            """,
            [
                ("A001", "顺丰速运", "SF100001", "运输中"),
                ("A002", "中通快递", "ZT100002", "已签收"),
                ("A003", "圆通速递", "YT100003", "运输中"),
            ],
        )

        connection.executemany(
            """
            INSERT OR IGNORE INTO refunds
            (order_id, refund_amount, refund_status)
            VALUES (?, ?, ?)
            """,
            [
                ("A003", 99.00, "处理中"),
            ],
        )


def reset_database():
    """删除数据库并重新初始化，仅用于测试环境。"""

    if DATABASE_PATH.exists():
        DATABASE_PATH.unlink()

    initialize_database()


if __name__ == "__main__":
    initialize_database()
    print(f"数据库初始化完成：{DATABASE_PATH}")
