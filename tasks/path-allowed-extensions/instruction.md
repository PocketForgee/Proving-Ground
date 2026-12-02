# Restrict `click.Path` to allowed file extensions

Commands that read a config or data file usually accept only some formats, for example `--config settings.yaml` but not `settings.txt`. Today users validate the suffix in a callback, after Click has already accepted the value. Add an option to `click.Path` that rejects values with the wrong extension.

## Requirements

- **R1.** `click.Path` accepts a new keyword argument `allowed_extensions`, a sequence of allowed extensions such as `(".json", ".yaml")`. It is stored as the attribute `allowed_extensions`: a `tuple` of strings, or `None` when not given. The default is `None`, which means no extension check, so existing behaviour is unchanged.
- **R2.** Every extension must start with a dot. Otherwise `click.Path` raises `ValueError` when it is created, with the message `Path extensions must start with '.': '<extension>'.` (the first invalid extension in `repr` form).
- **R3.** When `allowed_extensions` is set, a value is accepted only if its file name ends with one of the extensions. The comparison is case-insensitive and multi-part extensions work (`".tar.gz"` accepts `backup.TAR.GZ`). The check applies whether or not the path exists, and runs before any other check (such as `exists=True`).
- **R4.** A rejected value is a bad parameter with the message `<Name> '<value>' does not have an allowed extension (<list>).` where `<Name>` is the type's capitalised name as used in Click's other path errors (`Path`, `File` or `Directory`), `<value>` is the value as given and `<list>` is the allowed extensions joined with `, `, in the given order. On the command line this is a usage error with exit code 2.
- **R5.** The single dash `-` accepted by `allow_dash=True` is never subject to the extension check.

Do not change the behaviour of `click.Path` when `allowed_extensions` is not given.
