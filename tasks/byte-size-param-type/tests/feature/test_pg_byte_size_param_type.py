import pytest

import click
from click.testing import CliRunner


def _cli():
    @click.command()
    @click.option("--size", type=click.ByteSize(), default=1024, show_default=True)
    def cli(size):
        click.echo(repr(size))

    return cli


def _run(*args):
    return CliRunner().invoke(_cli(), list(args))


def test_r1_public_type():
    from click import ByteSize

    assert ByteSize is click.ByteSize
    assert issubclass(ByteSize, click.ParamType)
    assert ByteSize().name == "size"
    assert repr(ByteSize()) == "ByteSize"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("10", 10),
        ("1.5KB", 1500),
        (" 2gb ", 2_000_000_000),
        ("3 MB", 3_000_000),
        ("1.5 MiB", 1_572_864),
        ("0.1MB", 100_000),
    ],
)
def test_r2_number_and_unit(raw, expected):
    assert click.ByteSize().convert(raw, None, None) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("512", 512),
        ("7B", 7),
        ("10KB", 10_000),
        ("4kib", 4096),
        ("1TB", 10**12),
        ("1TiB", 1024**4),
        ("2GiB", 2 * 1024**3),
        ("3mib", 3 * 1024**2),
    ],
)
def test_r3_units(raw, expected):
    value = click.ByteSize().convert(raw, None, None)
    assert value == expected
    assert type(value) is int


def test_r3_on_command_line():
    result = _run("--size", "1.5 MiB")
    assert result.exit_code == 0, result.output
    assert result.output == "1572864\n"


def test_r4_int_passthrough_and_default():
    assert click.ByteSize().convert(4096, None, None) == 4096
    assert click.ByteSize().convert(0, None, None) == 0
    result = _run()
    assert result.exit_code == 0, result.output
    assert result.output == "1024\n"


@pytest.mark.parametrize(
    "raw", ["", "-5", "-1KB", "10XB", ".5MB", "1.2.3", "1.5B", "abc", "MB", "1 0KB"]
)
def test_r5_invalid_values(raw):
    with pytest.raises(click.BadParameter) as exc:
        click.ByteSize().convert(raw, None, None)
    assert exc.value.message == f"{raw!r} is not a valid byte size."


def test_r5_bool_and_negative_int_rejected():
    with pytest.raises(click.BadParameter):
        click.ByteSize().convert(True, None, None)
    with pytest.raises(click.BadParameter):
        click.ByteSize().convert(-1, None, None)


def test_r5_usage_error_exit_code():
    result = _run("--size", "12parsecs")
    assert result.exit_code == 2
    assert "'12parsecs' is not a valid byte size." in result.output


def test_r6_help_metavar():
    result = _run("--help")
    assert result.exit_code == 0
    assert "--size SIZE" in result.output
