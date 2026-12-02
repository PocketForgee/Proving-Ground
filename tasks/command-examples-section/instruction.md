# Show usage examples in command help

Good CLI help pages (git, kubectl, gh) end with a few copy-pasteable examples. In Click, authors cram examples into the epilog, where they are re-wrapped and lose the command name. Add first-class usage examples that Click renders in a consistent "Examples" section.

## Requirements

- **R1.** `click.Command` and `click.Group` (and so the `@click.command`, `@click.group` and `@group.command` decorators) accept a new keyword argument `examples`. It is a sequence whose items are either a string of example arguments, or a `(arguments, description)` tuple. The value is stored as the attribute `command.examples`, always a `list`. The default is an empty list.
- **R2.** When a command has examples, its help page contains a section with the heading `Examples:`. The section comes after the options (and, for groups, after the commands list) and before the epilog. If the command has no examples, no such section is shown and the help page is unchanged.
- **R3.** Each example is shown on its own line, indented by two spaces, as `$ ` followed by the full command path (as in the usage line, for example `cli sub`), a space, and the example arguments. If the arguments string is empty, the line is just `$ ` and the command path, with no trailing space. The arguments are written as given and are never re-wrapped.
- **R4.** For a `(arguments, description)` tuple, the description is shown on the lines after the example, indented by four spaces and wrapped to the help width like other help text.
- **R5.** Examples are shown in the order they were given.

Do not change the help output of commands without examples.
