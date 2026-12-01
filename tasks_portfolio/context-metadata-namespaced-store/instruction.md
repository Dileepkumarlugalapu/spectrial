# Specification: Namespaced Metadata Store on Context

## Objective
Add dedicated namespaced storage methods to the `Context` class to prevent key collisions when multiple plugins, extensions, or decoupled components store custom data within `ctx.meta`.

---

## Requirements

### 1. Namespaced Metadata Methods on `Context`
The `Context` class must provide three new instance methods to manage namespaced data securely within `ctx.meta`:

*   **`set_meta(namespace: str, key: str, value: Any) -> None`**
    *   Stores a value under a specific `namespace` and `key`.
    *   If the namespace dictionary does not yet exist within `ctx.meta`, it must be created automatically.
    *   Overwrites any existing value associated with the given `key` in that `namespace`.

*   **`get_meta(namespace: str, key: str, default: Any = None) -> Any`**
    *   Retrieves a value stored under the specified `namespace` and `key`.
    *   If the `namespace` does not exist in `ctx.meta`, or if the `key` does not exist within that namespace, returns the `default` value (which defaults to `None`).

*   **`ensure_meta(namespace: str, key: str, default: Any = None) -> Any`**
    *   Acts similarly to `dict.setdefault` for namespaced data.
    *   If the `namespace` does not exist in `ctx.meta`, it must be created.
    *   If the `key` already exists within the `namespace`, returns its current value.
    *   If the `key` does not exist within the `namespace`, sets it to `default` (or `None` if not specified) and returns that value.
    *   *Alternative callable form:* If `default` is a callable (e.g., a factory function like `list` or `dict`), and the `key` does not exist, invoke the callable with zero arguments, store the resulting return value under the `key`, and return it.

---

## Edge Cases & Error Handling

*   **Non-existent Namespaces/Keys on Retrieval:** Calling `get_meta` on a namespace or key that has not been initialized must not raise a `KeyError`; it must safely return the specified default value.
*   **Type Safety of Namespaces:** The `namespace` and `key` parameters must be treated as hashable types (typically strings). Passing non-hashable types as keys should raise standard Python hashing errors.
*   **Backward Compatibility:** Direct access, iteration, and mutation of `ctx.meta` dictionaries (e.g., `ctx.meta[...] = ...`) must continue to work exactly as before without interference from the new namespaced methods.