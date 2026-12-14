
from datetime import datetime, timezone
from html import escape
from pathlib import Path


class HTMLReportGenerator:
    """生成 MCP Agent 综合测试 HTML 报告。"""

    def __init__(self, output_path="reports/mcp_full_test_report.html"):
        self.output_path = Path(output_path)

    def generate(
        self,
        test_results,
        trace_records=None,
        evaluation_result=None,
        regression_result=None,
        environment=None,
    ):
        trace_records = trace_records or []
        environment = environment or {}

        summary = self._build_summary(test_results)

        html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MCP Agent 综合测试报告</title>
<style>
* {{ box-sizing: border-box; }}
body {{
    margin: 0;
    padding: 28px;
    background: #f5f7fa;
    color: #263238;
    font-family: Arial, "Microsoft YaHei", sans-serif;
}}
.container {{ max-width: 1200px; margin: auto; }}
h1 {{ margin-bottom: 8px; }}
h2 {{ margin-top: 32px; border-bottom: 1px solid #ddd; padding-bottom: 10px; }}
.subtitle {{ color: #687782; margin-bottom: 28px; }}
.cards {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 14px;
}}
.card, .panel {{
    background: white;
    border-radius: 10px;
    padding: 18px;
    box-shadow: 0 1px 5px rgba(0,0,0,.05);
}}
.card .number {{ font-size: 28px; font-weight: bold; margin-top: 8px; }}
.success {{ color: #16834a; }}
.failed {{ color: #c62828; }}
.skipped {{ color: #9a6700; }}
.muted {{ color: #718096; }}
table {{
    width: 100%;
    border-collapse: collapse;
    background: white;
    border-radius: 8px;
    overflow: hidden;
}}
th, td {{
    padding: 12px;
    border-bottom: 1px solid #edf0f2;
    text-align: left;
    vertical-align: top;
    overflow-wrap: anywhere;
}}
th {{ background: #eef2f6; }}
pre {{
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    background: #f6f7f9;
    padding: 12px;
    border-radius: 6px;
    font-size: 12px;
}}
.status {{
    display: inline-block;
    padding: 4px 9px;
    border-radius: 12px;
    font-size: 12px;
    background: #edf0f2;
}}
.status.pass {{ color: #16834a; background: #e7f6ed; }}
.status.fail {{ color: #c62828; background: #fdecec; }}
.status.skip {{ color: #9a6700; background: #fff4d6; }}
.panel {{ margin-top: 14px; }}
.notice {{
    background: #fff8e6;
    border-left: 4px solid #d99a00;
    padding: 14px;
    border-radius: 6px;
}}
.footer {{ color: #718096; margin-top: 35px; font-size: 12px; }}
</style>
</head>
<body>
<div class="container">
<h1>MCP Agent 综合自动化测试报告</h1>
<div class="subtitle">
生成时间：{escape(datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"))}
</div>

<h2>一、测试执行概览</h2>
<div class="cards">
    {self._metric_card("测试总数", summary["total"])}
    {self._metric_card("通过", summary["passed"], "success")}
    {self._metric_card("失败", summary["failed"], "failed")}
    {self._metric_card("跳过", summary["skipped"], "skipped")}
    {self._metric_card("通过率", f'{summary["pass_rate"]:.2f}%')}
</div>

<h2>二、测试模块统计</h2>
{self._render_module_table(test_results)}

<h2>三、失败用例详情</h2>
{self._render_failures(test_results)}

<h2>四、Trace 追踪情况</h2>
{self._render_traces(trace_records)}

<h2>五、Agent 质量评估</h2>
{self._render_evaluation(evaluation_result)}

<h2>六、新旧版本回归对比</h2>
{self._render_regression(regression_result)}

<h2>七、执行环境</h2>
{self._render_environment(environment)}

<div class="footer">
本报告由项目内 HTMLReportGenerator 自动生成。
未执行或未接入的数据不会被虚构为真实测试结果。
</div>
</div>
</body>
</html>
"""

        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.output_path.write_text(html, encoding="utf-8")

        return self.output_path

    def _build_summary(self, results):
        total = len(results)
        passed = sum(x["outcome"] == "passed" for x in results)
        failed = sum(x["outcome"] == "failed" for x in results)
        skipped = sum(x["outcome"] == "skipped" for x in results)

        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "pass_rate": round(
                passed / total * 100, 2
            ) if total else 0,
        }

    def _metric_card(self, title, value, color=""):
        return f"""
        <div class="card">
            <div class="muted">{escape(str(title))}</div>
            <div class="number {color}">{escape(str(value))}</div>
        </div>
        """

    def _render_module_table(self, results):
        modules = {}

        for item in results:
            module = item.get("module", "未知模块")
            modules.setdefault(module, {
                "total": 0,
                "passed": 0,
                "failed": 0,
                "skipped": 0,
            })

            modules[module]["total"] += 1
            modules[module][item["outcome"]] += 1

        if not modules:
            return '<div class="panel muted">暂无测试执行数据</div>'

        rows = []

        for module, data in sorted(modules.items()):
            rows.append(
                "<tr>"
                f"<td>{escape(module)}</td>"
                f"<td>{data['total']}</td>"
                f"<td class='success'>{data['passed']}</td>"
                f"<td class='failed'>{data['failed']}</td>"
                f"<td class='skipped'>{data['skipped']}</td>"
                "</tr>"
            )

        return """
        <table>
        <tr><th>测试模块</th><th>总数</th><th>通过</th>
        <th>失败</th><th>跳过</th></tr>
        """ + "".join(rows) + "</table>"

    def _render_failures(self, results):
        failures = [
            item for item in results
            if item["outcome"] == "failed"
        ]

        if not failures:
            return '<div class="panel success">本次没有失败用例。</div>'

        blocks = []

        for item in failures:
            blocks.append(f"""
            <div class="panel">
                <strong>{escape(item.get("nodeid", "未知测试"))}</strong>
                <p class="failed">测试失败</p>
                <pre>{escape(item.get("longrepr", "无异常详情"))}</pre>
            </div>
            """)

        return "".join(blocks)

    def _render_traces(self, records):
        if not records:
            return """
            <div class="notice">
            当前没有可展示的 Trace 执行记录。
            TraceRecorder 已有独立单元测试，但尚未接入真实 MCPAgent，
            因此本报告不会将模拟链路描述为真实 Agent 执行链路。
            </div>
            """

        rows = []

        for record in records:
            rows.append(f"""
            <tr>
                <td>{escape(str(record.get("trace_id", "未知")))}</td>
                <td>{escape(str(record.get("case_id", "未知")))}</td>
                <td>{escape(str(record.get("status", "未知")))}</td>
                <td>{escape(str(record.get("span_count", 0)))}</td>
                <td>{escape(str(record.get("source", "未标注")))}</td>
            </tr>
            """)

        return """
        <table>
        <tr><th>Trace ID</th><th>用例 ID</th><th>状态</th>
        <th>Span 数量</th><th>记录来源</th></tr>
        """ + "".join(rows) + "</table>"

    def _render_evaluation(self, result):
        if not result:
            return '<div class="panel muted">暂无真实 Agent 质量评估数据。</div>'

        fields = (
            "total",
            "passed",
            "failed",
            "pass_rate",
            "tool_selection_accuracy",
            "parameter_accuracy",
            "task_completion_rate",
        )

        rows = []

        for field in fields:
            if field in result:
                rows.append(
                    f"<tr><td>{escape(field)}</td>"
                    f"<td>{escape(str(result[field]))}</td></tr>"
                )

        return (
            "<table><tr><th>评估指标</th><th>结果</th></tr>"
            + "".join(rows)
            + "</table>"
        )

    def _render_regression(self, result):
        if not result:
            return '<div class="panel muted">暂无新旧版本回归对比数据。</div>'

        summary = result.get("summary", {})
        metrics = result.get("metrics_diff", {})

        rows = []

        for field, value in summary.items():
            rows.append(
                f"<tr><td>{escape(str(field))}</td>"
                f"<td>{escape(str(value))}</td></tr>"
            )

        metric_rows = []

        for field, value in metrics.items():
            metric_rows.append(
                f"<tr><td>{escape(str(field))}</td>"
                f"<td>{escape(str(value.get('baseline')))}</td>"
                f"<td>{escape(str(value.get('current')))}</td>"
                f"<td>{escape(str(value.get('diff')))}</td></tr>"
            )

        return (
            "<h3>用例变化统计</h3>"
            "<table><tr><th>变化类型</th><th>数量</th></tr>"
            + "".join(rows)
            + "</table>"
            "<h3>指标变化</h3>"
            "<table><tr><th>指标</th><th>旧版</th>"
            "<th>新版</th><th>变化</th></tr>"
            + "".join(metric_rows)
            + "</table>"
        )

    def _render_environment(self, environment):
        if not environment:
            return '<div class="panel muted">未提供环境信息。</div>'

        rows = []

        for key, value in environment.items():
            rows.append(
                f"<tr><td>{escape(str(key))}</td>"
                f"<td>{escape(str(value))}</td></tr>"
            )

        return (
            "<table><tr><th>环境字段</th><th>值</th></tr>"
            + "".join(rows)
            + "</table>"
        )

def generate_html_report(
    test_results=None,
    trace_records=None,
    evaluation_result=None,
    regression_result=None,
    environment=None,
):
    """兼容旧入口，同时支持新报告数据。"""
    generator = HTMLReportGenerator()

    return generator.generate(
        test_results=test_results or [],
        trace_records=trace_records,
        evaluation_result=evaluation_result,
        regression_result=regression_result,
        environment=environment,
    )