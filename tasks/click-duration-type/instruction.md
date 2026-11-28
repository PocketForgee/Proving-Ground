# Add a `Duration` parameter type

Command-line tools often take time spans such as `--timeout 1h30m` or `--retry-after 45s`. Today every Click user has to parse these by hand. Add a built-in parameter type for them.

## Requirements

- **R1.** Expose a new parameter type `click.Duration` (importable as `from click import Duration`). Its `name` is `"duration"` and `repr(Duration())` is `"Duration"`.
- **R2.** It converts strings made of one or more `<integer><unit>` parts into a `datetime.timedelta`. Units are `d` (days), `h` (hours), `m` (minutes) and `s` (seconds). Parts appear in that order (`d`, `h`, `m`, `s`) and each unit at most once. Examples: `"2d"`, `"1h30m"`, `"45s"`, `"1d2h3m4s"`. Matching is case-insensitive and surrounding whitespace is ignored.
- **R3.** A bare non-negative integer string is a number of seconds: `"90"` becomes `timedelta(seconds=90)`.
- **R4.** Any other value is rejected as a bad parameter with the message `'<value>' is not a valid duration.` (the original value in `repr` form). On the command line this is a usage error with exit code 2. This includes the empty string, unknown units (`"5w"`), units out of order (`"30m1h"`), repeated units (`"1h1h"`), negative numbers and decimals.
- **R5.** If the value is already a `datetime.timedelta`, it is returned unchanged (so `default=timedelta(...)` works).
- **R6.** In help output, an option using this type shows the metavar `DURATION`.

Do not change the behaviour of any existing parameter type.
