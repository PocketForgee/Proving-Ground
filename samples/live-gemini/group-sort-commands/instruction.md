# Preserve Command Order in Groups

Command-line interfaces often logically group subcommands by workflow step or frequency of use (for example `init`, `build`, `deploy`). By default, Click sorts subcommands alphabetically in help output, breaking intentional subcommand ordering.

Add a `sort_commands` parameter to `Group` to allow preserving declaration order.

## Requirements

- **R1.** `click.Group` accepts a boolean keyword argument `sort_commands` in `__init__`, which defaults to `True`. The value is exposed as the attribute `Group.sort_commands`.
- **R2.** When `sort_commands=True` (default), `Group.list_commands(ctx)` returns subcommand names sorted alphabetically. Subcommands listed in `--help` output appear in alphabetical order.
- **R3.** When `sort_commands=False`, `Group.list_commands(ctx)` returns subcommand names in their original declaration/addition order. Subcommands listed in `--help` output preserve this original declaration order.
- **R4.** `click.CommandCollection` accepts `sort_commands` in `__init__` (defaulting to `True`), stored as attribute `CommandCollection.sort_commands`. When `sort_commands=False`, `CommandCollection.list_commands(ctx)` returns subcommand names preserving appearance order across its own subcommands and its sources (deduplicating command names by keeping their first occurrence).
- **R5.** The `@click.group` decorator and the `@Group.group` shortcut method accept the `sort_commands` keyword argument and pass it to the instantiated group object.
