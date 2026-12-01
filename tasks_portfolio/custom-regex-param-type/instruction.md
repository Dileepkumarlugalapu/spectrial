# Engineering Specification: Custom RegEx Parameter Type

## Overview
Introduce a new parameter type, `RegEx`, to validate and process command-line string inputs against regular expressions. This type subclasses the core parameter type base class and integrates seamlessly into the existing type conversion and validation pipeline.

---

## Public API & Initialization

### The `RegEx` Class
The `RegEx` class must be exposed publicly as part of the types module.

*   **Initialization Signature:**
    ```python
    RegEx(match_pattern, flags=0, group=None)
    ```
*   **Parameters:**
    *   `match_pattern`: A regular expression. Can be provided as a `str` or as a pre-compiled regular expression object (via `re.compile`).
    *   `flags`: Integer flags (e.g., `re.IGNORECASE`) passed to `re.compile` if `match_pattern` is a string. If `match_pattern` is already a compiled pattern, passing explicit flags alongside it should raise a `ValueError`.
    *   `group`: Optional specifier for extraction behavior:
        *   `None` (default): Returns the entire matched string.
        *   An `int` or `str`: Extracts and returns a specific numbered or named capture group using `re.Match.group(...)`.
        *   A `tuple` of `int` and/or `str`: Extracts and returns a tuple of multiple capture groups using `re.Match.group(...)`.

---

## Behavioral Requirements & Conversion

1.  **Metavar:**
    *   The parameter type's `.name` attribute or metavar representation should reflect its regex-based nature (e.g., `"regex"`).

2.  **Matching and Validation:**
    *   During parameter conversion, the input value (expected to be a string) is tested against the compiled pattern using `re.search` (or `re.match` depending on full-string anchoring requirements; standard behavior for pattern matching types should use search or match consistently, but the input must satisfy the pattern). *Note: Ensure matching validates the relevant portion or full string as standard for pattern matching.*
    *   If the input fails to match the regular expression, it must raise a `BadParameter` exception.
    *   The error message in the `BadParameter` exception must clearly indicate that the input is invalid and optionally mention the expected pattern or format.

3.  **Return Value:**
    *   If the match succeeds, the type returns either the full matching string, the requested single capture group, or the tuple of requested capture groups, according to the `group` initialization parameter.

---

## Edge Cases & Error Handling

*   **Invalid Regex Patterns:** If an invalid string pattern is passed to initialization without flags causing conflicts, or if compilation fails, standard library regex compilation errors (`re.error`) should be allowed to propagate during initialization.
*   **Type Mismatches:** If non-string inputs are passed to the type's conversion method (outside of normal CLI string passing), handle them gracefully or let standard parameter conversion fail according to standard type conventions.
*   **Missing Groups:** If a `group` (integer or string name) is specified that does not exist in the regular expression, a `IndexError` or `KeyError` raised during matching should be caught and converted into a `BadParameter` error indicating a configuration or matching failure.