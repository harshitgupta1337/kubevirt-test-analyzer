#!/usr/bin/env python3
"""Filter and print JUnit test names by status (failed, passed, skipped, errored).

Usage:
    python filter_junit_tests.py <junit_xml_file> [--status STATUS] [--substring SUBSTRING]

Examples:
    # Print failed tests
    python filter_junit_tests.py junit.xml --status failed

    # Print passed tests containing "network" (case-insensitive)
    python filter_junit_tests.py junit.xml --status passed --substring network

    # Print skipped tests
    python filter_junit_tests.py junit.xml --status skipped

    # Print errored tests
    python filter_junit_tests.py junit.xml --status errored

    # Print all tests matching a substring regardless of status
    python filter_junit_tests.py junit.xml --substring migrate

    # Print all tests (no filters)
    python filter_junit_tests.py junit.xml
"""

import argparse
import sys
import xml.etree.ElementTree as ET


def classify_test(testcase):
    """Return the status of a testcase element: 'failed', 'errored', 'skipped', or 'passed'."""
    if testcase.findall("./failure"):
        return "failed"
    if testcase.findall("./error"):
        return "errored"
    if testcase.findall("./skipped"):
        return "skipped"
    return "passed"


def filter_tests(filename, status=None, substring=None):
    """Yield test names from a JUnit XML file matching the given filters.

    Args:
        filename: Path to the JUnit XML file.
        status: If set, only include tests with this status
                ('failed', 'passed', 'skipped', 'errored').
        substring: If set, only include tests whose name contains this
                   substring (case-insensitive).
    """
    tree = ET.parse(filename)
    root = tree.getroot()

    # Support both <testsuites><testsuite><testcase> and flat <testsuite><testcase>
    testcases = root.findall(".//testcase")

    for tc in testcases:
        tc_status = classify_test(tc)
        name = tc.get("name", "")

        if status and tc_status != status:
            continue
        if substring and substring.lower() not in name.lower():
            continue

        yield name


def main():
    parser = argparse.ArgumentParser(
        description="Filter and print JUnit test names by status and/or substring."
    )
    parser.add_argument(
        "file",
        help="Path to the JUnit XML file.",
    )
    parser.add_argument(
        "--status",
        choices=["failed", "passed", "skipped", "errored"],
        default=None,
        help="Filter tests by status (default: all statuses).",
    )
    parser.add_argument(
        "--substring",
        default=None,
        help="Filter tests whose name contains this substring (case-insensitive).",
    )

    args = parser.parse_args()

    count = 0
    for name in filter_tests(args.file, status=args.status, substring=args.substring):
        print(name)
        count += 1

    # Print summary to stderr so it doesn't pollute piped output
    filters = []
    if args.status:
        filters.append(f"status={args.status}")
    if args.substring:
        filters.append(f'substring="{args.substring}"')
    filter_desc = ", ".join(filters) if filters else "none"
    print(f"\n--- {count} test(s) matched (filters: {filter_desc}) ---", file=sys.stderr)


if __name__ == "__main__":
    main()
