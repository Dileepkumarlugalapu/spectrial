# Engineering Specification: Add Grid Table Layout Support to `HelpFormatter`

## Overview
Extend `HelpFormatter` to support structured tabular data rendering via a new method, `write_grid`. This feature enables multi-column alignment, automatic terminal width constraint handling, and cell text wrapping for tabular help content.

---

## Public API & Behavioral Requirements

### 1. The `write_grid` Method
`HelpFormatter` must provide a public method `write_grid` (or equivalent context manager/method interface) designed to format lists of row sequences.

#### Signature & Parameters
* **`rows`**: An iterable of sequences (lists or tuples), where each sequence represents a row of cells.
* **`col_max`** (optional): An integer or list of integers defining maximum constraints or overrides for column widths.
* **`col_spacing`** (optional): An integer specifying the number of spaces between adjacent columns (defaults to a standard padding appropriate for terminal help output).
* **`header`** (optional, `bool = False`): When `True`, treats the first row as a header row and renders a `-` divider line below it.

#### Behavior & Layout Rules
* **Header Support**: If a header row is supplied, it must be distinctly rendered (e.g., separated by a divider or distinct formatting) from data rows.
* **Column Width Calculation**: 
  * Column widths must be dynamically computed based on the content of the cells across all rows, bounded by the formatting context's available terminal width.
  * If explicit column constraints (`col_max`) are provided, calculated widths must respect those maximum limits.
* **Cell Wrapping**: 
  * Long text strings within cells must automatically wrap to fit within their assigned column width.
  * Wrapped lines within a single cell must align vertically beneath the start of that cell across subsequent lines in the same row.
* **Indentation**: The entire grid must respect the current indentation level of the `HelpFormatter` instance.

---

## Edge Cases & Error Handling

* **Empty Input**: Passing an empty list or empty iterable of rows must result in no output written to the formatter, without raising exceptions.
* **Unequal Row Lengths**: If rows contain varying numbers of columns, missing cells in shorter rows must be treated as empty strings.
* **Terminal Width Overflow**: When total content width exceeds the maximum available width of the formatter, columns must gracefully shrink or wrap text aggressively to prevent line-wrapping corruption or unexpected horizontal scrolling artifacts.
* **Zero or Negative Widths**: Configuration parameters specifying column widths or spacings must be validated; non-positive values must raise a `ValueError`.