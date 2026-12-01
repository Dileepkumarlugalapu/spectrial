# Engineering Specification: Native Subcommand Alias Support for Click Groups

## Overview
This specification defines native subcommand aliasing support for Click `Command` and `Group` objects, associated decorators (`@click.command`, `@click.group`), `Group.add_command`, help output formatting, and shell completion.

Developers can assign one or more string aliases to a subcommand. A `Group` will resolve aliases to their target `Command` during command execution, render alias names alongside primary command names in help text, and provide shell completions for both primary command names and aliases.

---

## Public API Changes

### 1. `Command` and Decorators

#### `click.Command`
- `click.Command` constructor accepts an `aliases` parameter:
  - Type: `Optional[Iterable[str]]` (defaults to `None`).
  - Accessing `command.aliases` returns a list of string aliases associated with the command (defaults to `[]` if no aliases were provided).

#### Decorators: `@click.command`, `@click.group`, `Group.command`, `Group.group`
- `@click.command(..., aliases=None)` accepts an optional `aliases` parameter (list/tuple of strings) and passes it to the `Command` constructor.
- `@click.group(..., aliases=None)` accepts an optional `aliases` parameter and passes it to the `Group` constructor.
- `Group.command(..., aliases=None)` and `Group.group(..., aliases=None)` forward `aliases` to the underlying command/group creation.

---

### 2. `Group.add_command`

- Signature: `Group.add_command(cmd: Command, name: Optional[str] = None, aliases: Optional[Iterable[str]] = None)`
- Behavior:
  - Registers `cmd` under the primary name `name` (or `cmd.name` if `name` is `None`).
  - If `aliases` is explicitly provided, it specifies the aliases for this registration in the group. If `aliases` is `None`, the group uses `cmd.aliases`.
  - Passing `aliases` to `add_command` sets or overrides the alias mapping for that command within the group context without requiring mutation of `cmd.aliases` directly if explicit group-level aliases are given.

---

## Behavioral Specifications

### 1. Command Resolution (`Group.get_command` & `Group.resolve_command`)

- `Group.get_command(ctx, cmd_name)`:
  1. Checks if `cmd_name` matches an explicitly registered primary command name. If matched, returns the corresponding `Command`.
  2. If `cmd_name` does not match any primary command name, checks if `cmd_name` matches any registered alias for subcommands in the group. If matched, returns the target `Command`.
  3. Returns `None` if `cmd_name` is neither a primary name nor a registered alias.

- **Precedence Rule:** Primary command names take precedence over aliases. If `cmd_name` is registered as a primary name for Command A and as an alias for Command B, `Group.get_command(ctx, cmd_name)` returns Command A.

- **Execution Context:**
  - Invoking a subcommand via any of its registered aliases executes the command with identical context (`click.Context`), parameters, and argument parsing rules as executing it via its primary name.

---

### 2. Help Output Formatting (`Group.format_commands`)

When rendering the help output for a `Group` (e.g., `group.get_help(ctx)` or `group --help`):
- Subcommands registered with aliases display their primary name followed by their aliases formatted as:
  ```
  name (alias1, alias2)
  ```
- Example:
  For a command with primary name `"remove"` and aliases `["rm", "del"]`:
  ```
  Commands:
    remove (rm, del)  Remove a resource.
  ```
- Subcommands without aliases continue to display only their primary name:
  ```
  Commands:
    list              List all resources.
  ```

---

### 3. Shell Completion (`Group.shell_complete`)

- When completing subcommands for a `Group` context:
  - `Group.shell_complete(ctx, incomplete)` returns `CompletionItem` candidates matching `incomplete` for both primary command names and all registered aliases.
  - Completion items for aliases use the target subcommand's short help or description as their help text.

---

## Edge Cases & Errors

1. **Non-string Aliases:**
   - Providing non-string elements in `aliases` (e.g., numbers or `None`) should raise a `TypeError`.

2. **Empty or Duplicate Aliases:**
   - Empty strings as aliases should be ignored or raise `ValueError`.
   - If multiple aliases within the same command are identical (e.g., `aliases=['rm', 'rm']`), duplicate aliases should be deduplicated.

3. **Subcommand Listing:**
   - `Group.list_commands(ctx)` continues to return only primary command names (sorted alphabetically), preserving standard programmatic listing of unique commands while lookup (`get_command`), help formatting, and shell completion handle alias resolution.