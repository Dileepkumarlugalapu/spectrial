# Engineering Specification: Interactive Checkbox Multi-Select Prompt

## Overview
Add a new terminal UI utility function, `checkbox`, to allow users to interactively select multiple items from a list of choices using terminal navigation (arrow keys) and toggling (spacebar), with proper fallbacks for non-interactive environments.

---

## Public API

### `checkbox`
A new public function added to the terminal UI module (`click.termui` / `click`).

**Signature:**
```python
def checkbox(
    text: str,
    choices: list[str] | list[tuple[str, Any]],
    default: list[Any] | None = None,
    value_proc: Callable[[str], Any] | None = None,
    show_default: bool = True,
    prompt_suffix: str = ": ",
    required: bool = False,
) -> list[Any]:
```

#### Parameters
* **`text`** (`str`): The prompt title or question displayed to the user.
* **`choices`** (`list`): A list of choices. Can be a list of strings or a list of tuples `(label, value)`. If a plain list of strings is provided, the label and value are identical.
* **`default`** (`list[Any] | None`): A list of values that should be pre-selected when the prompt initializes.
* **`value_proc`** (`Callable[[str], Any] | None`): An optional processor function applied to choice values.
* **`show_default`** (`bool`): Whether to display the default selections in the prompt text. Defaults to `True`.
* **`prompt_suffix`** (`str`): The suffix string appended after the prompt text. Defaults to `": "`.
* **`required`** (`bool`): If `True`, the prompt will prevent confirmation if zero items are selected, displaying an error message. Defaults to `False`.

#### Returns
* `list[Any]`: A list containing the values of all selected choices.

---

## Behavior and Interaction

### Interactive Rendering
1. **Layout**:
   * The prompt displays the `text` title followed by the list of choices.
   * Each choice is rendered with a visual indicator showing its selection state (e.g., `[ ]` for unselected, `[x]` for selected).
   * The currently highlighted (focused) choice must be visually distinguished (e.g., using a pointer like `>` or highlighting).
2. **Key Bindings**:
   * **Up Arrow / Down Arrow** (or equivalent navigation keys like `k` / `j`): Move the focus cursor up and down through the list of choices. Navigation should either clamp at the boundaries or wrap around gracefully.
   * **Spacebar**: Toggle the selection state (`[ ]` $\leftrightarrow$ `[x]`) of the currently focused choice.
   * **Enter / Return**: Confirm the current selection and exit the prompt.
   * **Ctrl+C / Abort**: Raise a `Abort` exception (consistent with other Click prompts).

### Non-Interactive and Fallback Behavior
* If the terminal stream is not interactive (e.g., `sys.stdin` is not a TTY, or output is piped/redirected), the prompt must fail gracefully or raise an appropriate `UsageError` or `EOFError`, matching the behavior of existing Click prompts (e.g., `click.choice`).

### Error Handling & Validation
* If `required=True` and the user attempts to confirm with zero items selected, the prompt must display a validation error message (e.g., `"Error: You must select at least one item."`) and remain active, preventing submission until at least one item is selected.
* If invalid default values are passed that do not match any available choice, ignore them or raise a `BadParameter` / `UsageError`.