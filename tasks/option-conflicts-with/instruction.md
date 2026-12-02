# Let options declare which other options they conflict with

Many CLIs have options that make no sense together, such as `--json` and `--xml`, or `--quiet` and `--verbose`. Click users currently write a callback for every such pair, and the error messages differ from tool to tool. Add a declarative way to say that options are mutually exclusive.

## Requirements

- **R1.** `click.Option` (and therefore the `@click.option` decorator) accepts a new keyword argument `conflicts_with`. It takes the name of another parameter (the Python name, for example `"xml"`) or a sequence of such names. The value is stored as the attribute `option.conflicts_with`, always a `tuple` of strings. The default is an empty tuple.
- **R2.** When an option with `conflicts_with` is given explicitly and any of the named options is also given explicitly, the command fails with a usage error (exit code 2) and the message `Option '<a>' cannot be used together with '<b>'.` Here `<a>` is the first declared flag of the option that declares the conflict and `<b>` is the first declared flag of the conflicting option. The order of the options on the command line does not matter.
- **R3.** "Given explicitly" means the value came from the command line or from an environment variable. Values from a `default` or from the context's `default_map` never cause a conflict, and using only one of the options is always allowed.
- **R4.** Options that declare conflicts are checked in the command's parameter declaration order, and only the first conflict found is reported. For an option that names several conflicting options, the error names the first given one in declaration order. The conflict is reported before the command callback runs, so the callback is not invoked.

Do not change the behaviour of commands whose options do not use `conflicts_with`.
