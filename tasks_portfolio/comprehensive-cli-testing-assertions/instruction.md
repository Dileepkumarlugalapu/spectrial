# Specification: Comprehensive CLI Testing Result Assertions

This specification outlines the addition of fluent assertion methods to the `Result` class within the testing module. These methods simplify the validation of command execution outcomes, exit codes, output content, and JSON output structures in test suites.

## Requirements

### 1. Exit Code and Success Assertions
The `Result` class must provide methods to verify the command's exit status:
*   `assert_success()`: Asserts that the command completed successfully. 
    *   **Behavior:** Must verify that the exit code is `0`. If the exit code is non-zero, it must raise an `AssertionError` containing both the actual exit code and the captured standard error/output for diagnostics.
*   `assert_exit_code(code)`: Asserts that the command exited with a specific integer code.
    *   **Parameters:** `code` (integer).
    *   **Behavior:** If the actual exit code does not match the expected `code`, it must raise an `AssertionError` describing the mismatch.

### 2. Output Substring and Equality Assertions
The `Result` class must provide methods to verify the text output (combining stdout and stderr, or stdout specifically depending on standard runner behavior):
*   `assert_output_contains(expected)`: Asserts that the command output contains a specific substring.
    *   **Parameters:** `expected` (string).
    *   **Behavior:** If the substring is not present in the output, it must raise an `AssertionError`.
*   `assert_output_equals(expected)`: Asserts that the command output matches an expected string exactly (after accounting for standard stream stripping if applicable).
    *   **Parameters:** `expected` (string).
    *   **Behavior:** If the output does not match the expected string, it must raise an `AssertionError`.

### 3. Regex-Based Output Matching
*   `assert_output_match(pattern)`: Asserts that the command output matches a regular expression pattern.
    *   **Parameters:** `pattern` (string or compiled regex pattern).
    *   **Behavior:** Uses search/match semantics against the output. If the pattern does not match, it must raise an `AssertionError`.

### 4. JSON Output Parsing and Assertions
Commands that output structured data as JSON must be easily testable directly from the result object:
*   `assert_json_output(expected=None)`: Parses the command output as JSON.
    *   **Parameters:** `expected` (optional, any JSON-serializable structure, e.g., `dict`, `list`).
    *   **Behavior:** 
        1. Attempts to parse the result output as JSON. If parsing fails (due to invalid syntax), it must raise an `AssertionError`.
        2. If `expected` is provided, compares the parsed JSON structure to `expected` for equality. If they do not match, it must raise an `AssertionError`.
        3. Returns the parsed Python object (e.g., `dict` or `list`) to allow for further chained or custom assertions if desired.

## Error Handling and Edge Cases
*   All assertion methods must raise standard `AssertionError` instances (or subclasses thereof) with clear, descriptive failure messages containing both the expected and actual values.
*   Assertions must gracefully handle empty outputs, missing streams, and malformed JSON without throwing unexpected internal exceptions (like unhandled `KeyError` or `ValueError` from parsers). Instead, these must be caught and re-raised as descriptive `AssertionError`s.