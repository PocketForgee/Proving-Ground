# Add a `ByteSize` parameter type

Tools that deal with caches, uploads or memory limits take sizes such as `--max-upload 10MB` or `--cache 1.5GiB`. Today every Click user parses these by hand, usually with subtle unit bugs. Add a built-in parameter type that converts human-readable sizes into a number of bytes.

## Requirements

- **R1.** Expose a new parameter type `click.ByteSize` (importable as `from click import ByteSize`). Its `name` is `"size"` and `repr(ByteSize())` is `"ByteSize"`.
- **R2.** It converts a string `<number><unit>` into an `int` number of bytes. `<number>` is an unsigned integer or a decimal with digits on both sides of the point (`10`, `1.5`). `<unit>` is matched case-insensitively and may be separated from the number by spaces. Surrounding whitespace is ignored.
- **R3.** Supported units: no unit or `B` = 1 byte; decimal units `KB`, `MB`, `GB`, `TB` are powers of 1000; binary units `KiB`, `MiB`, `GiB`, `TiB` are powers of 1024. Examples: `"512"` is `512`, `"10KB"` is `10000`, `"1.5 MiB"` is `1572864`, `"2gb"` is `2000000000`. Decimal arithmetic is exact (`"0.1MB"` is `100000`).
- **R4.** If the value is already a non-negative `int` (not a `bool`), it is returned unchanged, so `default=1024` works.
- **R5.** Any other value is rejected as a bad parameter with the message `'<value>' is not a valid byte size.` (the original value in `repr` form). On the command line this is a usage error with exit code 2. This includes the empty string, negative numbers, unknown units (`"10XB"`), numbers without digits before the point (`".5MB"`), malformed numbers (`"1.2.3"`) and sizes that are not a whole number of bytes (`"1.5B"`).
- **R6.** In help output, an option using this type shows the metavar `SIZE`.

Do not change the behaviour of any existing parameter type.
