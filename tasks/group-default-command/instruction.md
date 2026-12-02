# Let a group run a default subcommand

Tools like `git stash` (which means `git stash push`) run a sensible subcommand when the user names none. In Click a group without a subcommand either shows help or runs only the group callback, so authors write custom `Group` subclasses to get this. Add built-in support for a default subcommand.

## Requirements

- **R1.** `click.Group` (and so the `@click.group` and `@group.group` decorators) accepts a new keyword argument `default_command`, the name of a subcommand. It is stored as the attribute `group.default_command`. The default is `None`, which keeps the current behaviour.
- **R2.** When a group with a `default_command` is invoked without a subcommand, Click invokes the named subcommand as if the user had typed its name with no further arguments. Group options given before it are still processed, the group callback runs first, and `ctx.invoked_subcommand` is the default command's name. This also works for groups with `chain=True`.
- **R3.** When `default_command` is set and `no_args_is_help` is not given, `no_args_is_help` defaults to `False`, so running the group with no arguments runs the default command. An explicit `no_args_is_help=True` still shows the help page.
- **R4.** If `default_command` names a command the group does not have, invoking the group without a subcommand fails with the usual usage error `No such command '<name>'.` and exit code 2.
- **R5.** Giving a subcommand explicitly behaves exactly as before. `default_command` takes precedence over `invoke_without_command=True` when no subcommand is given.
- **R6.** Because the subcommand becomes optional, the usage line of a group with a `default_command` shows the subcommand metavar in brackets, like `invoke_without_command=True` does: `[COMMAND] [ARGS]...` (or `[COMMAND1] [ARGS]... [COMMAND2 [ARGS]...]...` in chain mode). A custom `subcommand_metavar` is used unchanged.

Do not change the behaviour of groups without `default_command`.
