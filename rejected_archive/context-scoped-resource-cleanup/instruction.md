# Feature Specification: Context-Scoped Resource Finalizer Registration

## Overview
Enhance the `Context` class to support registering cleanup callbacks (`ctx.add_finalizer(callback)`) that execute automatically when the context scope exits, regardless of success, unhandled exceptions, or user aborts.

---

## Behavioral Requirements

### 1. Finalizer Registration API
- Add a method to the `Context` class named `add_finalizer`.
- The method must accept a single callable argument (the finalizer).
- Multiple finalizers may be registered on a single `Context` instance by calling `add_finalizer` multiple times.
- The return value of `add_finalizer` is not specified, but calling it must successfully store the callable for deferred execution.

### 2. Execution Order (LIFO)
- Registered finalizers must execute in **Last-In, First-Out (LIFO)** order when the context scope is torn down.
- If finalizers $F_1, F_2,$ and $F_3$ are registered in that order, they must execute in the sequence: $F_3$, then $F_2$, then $F_1$.

### 3. Guaranteed Execution & Teardown Scope
- Finalizers must execute automatically when the context exits its scope (e.g., when the context manager block exits or when command execution finishes within the context).
- Finalizer execution must be guaranteed even if:
  - The executed command completes successfully.
  - The executed command raises an unhandled exception.
  - The execution is interrupted by a user abort (such as a system exit or KeyboardInterrupt handled by the framework lifecycle).
- If multiple finalizers are registered and one of them raises an exception during execution, subsequent finalizers in the LIFO queue must still be executed. (Exception propagation rules: if multiple exceptions occur, or if an exception escapes the finalizer, standard Python exception chaining or propagation applies to the primary execution error and/or cleanup errors).

---

## Edge Cases and Error Handling

- **Empty Finalizer List:** If a context exits and no finalizers were registered via `add_finalizer`, teardown must proceed silently without error.
- **Nested Contexts:** When contexts are nested, each `Context` instance manages its own independent queue of finalizers. Exiting a child context must trigger only the child context's finalizers.
- **Re-entrancy / Multiple Teardowns:** Finalizers must execute exactly once per context teardown. Subsequent calls to teardown on an already-closed context must not re-execute registered finalizers.