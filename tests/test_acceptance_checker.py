
from evaluation.acceptance_checker import AcceptanceChecker


def make_test_data():
    test_cases = [
        {"id": "AGENT001"},
        {"id": "AGENT002"},
    ]

    actual_results = [
        {
            "actual_tools": ["query_logistics"],
            "actual_params": {
                "query_logistics": [{"order_id": "A001"}]
            },
            "task_status": "success",
        },
        {
            "actual_tools": ["query_order"],
            "actual_params": {
                "query_order": [{"order_id": "A002"}]
            },
            "task_status": "success",
        },
    ]

    trace_records = [
        {
            "trace_id": "trace-001",
            "case_id": "AGENT001",
            "spans": [],
        },
        {
            "trace_id": "trace-002",
            "case_id": "AGENT002",
            "spans": [],
        },
    ]

    evaluation_result = {
        "total": 2,
        "passed": 2,
        "failed": 0,
        "results": [
            {"case_id": "AGENT001", "passed": True},
            {"case_id": "AGENT002", "passed": True},
        ],
    }

    return (
        test_cases,
        actual_results,
        trace_records,
        evaluation_result,
    )


def test_acceptance_passes_with_complete_data():
    checker = AcceptanceChecker()

    result = checker.check(
        *make_test_data()
    )

    assert result["accepted"] is True
    assert result["failed_checks"] == 0


def test_acceptance_fails_when_result_missing():
    checker = AcceptanceChecker()

    (
        test_cases,
        actual_results,
        trace_records,
        evaluation_result,
    ) = make_test_data()

    actual_results.pop()

    result = checker.check(
        test_cases,
        actual_results,
        trace_records,
        evaluation_result,
    )

    assert result["accepted"] is False


def test_acceptance_fails_when_trace_missing():
    checker = AcceptanceChecker()

    (
        test_cases,
        actual_results,
        trace_records,
        evaluation_result,
    ) = make_test_data()

    trace_records.pop()

    result = checker.check(
        test_cases,
        actual_results,
        trace_records,
        evaluation_result,
    )

    assert result["accepted"] is False


def test_acceptance_fails_when_trace_id_duplicated():
    checker = AcceptanceChecker()

    (
        test_cases,
        actual_results,
        trace_records,
        evaluation_result,
    ) = make_test_data()

    trace_records[1]["trace_id"] = "trace-001"

    result = checker.check(
        test_cases,
        actual_results,
        trace_records,
        evaluation_result,
    )

    assert result["accepted"] is False


def test_acceptance_fails_when_sensitive_field_exists():
    checker = AcceptanceChecker()

    (
        test_cases,
        actual_results,
        trace_records,
        evaluation_result,
    ) = make_test_data()

    trace_records[0]["api_key"] = "example-secret"

    result = checker.check(
        test_cases,
        actual_results,
        trace_records,
        evaluation_result,
    )

    assert result["accepted"] is False


def test_acceptance_fails_when_evaluation_ids_missing():
    checker = AcceptanceChecker()

    (
        test_cases,
        actual_results,
        trace_records,
        evaluation_result,
    ) = make_test_data()

    evaluation_result["results"].pop()

    result = checker.check(
        test_cases,
        actual_results,
        trace_records,
        evaluation_result,
    )

    assert result["accepted"] is False
