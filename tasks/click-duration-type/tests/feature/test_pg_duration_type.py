"""Hidden feature tests for the Duration parameter type. Requirement IDs in names."""

from datetime import timedelta

import pytest

import click
from click.testing import CliRunner


def _cmd():
    @click.command()
    @click.option("--wait", type=click.Duration())
    def cli(wait):
        click.echo(repr(wait))

    return cli


def test_r1_exported_name_and_repr():
    from click import Duration

    assert Duration.name == "duration"
    assert repr(Duration()) == "Duration"
    assert isinstance(Duration(), click.ParamType)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2d", timedelta(days=2)),
        ("1h30m", timedelta(hours=1, minutes=30)),
        ("45s", timedelta(seconds=45)),
        ("1d2h3m4s", timedelta(days=1, hours=2, minutes=3, seconds=4)),
        ("10m", timedelta(minutes=10)),
        ("1H30M", timedelta(hours=1, minutes=30)),
        ("  5m ", timedelta(minutes=5)),
    ],
)
def test_r2_units(text, expected):
    assert click.Duration().convert(text, None, None) == expected


@pytest.mark.parametrize(
    ("text", "seconds"), [("90", 90), ("0", 0), ("3600", 3600)]
)
def test_r3_bare_integer_is_seconds(text, seconds):
    assert click.Duration().convert(text, None, None) == timedelta(seconds=seconds)


@pytest.mark.parametrize(
    "bad", ["", "5w", "30m1h", "1h1h", "-5s", "1.5h", "h", "1 h", "abc"]
)
def test_r4_invalid_values_rejected(bad):
    with pytest.raises(click.BadParameter) as exc:
        click.Duration().convert(bad, None, None)
    assert f"{bad!r} is not a valid duration." in exc.value.message


def test_r4_cli_usage_error_exit_code():
    result = CliRunner().invoke(_cmd(), ["--wait", "5w"])
    assert result.exit_code == 2
    assert "'5w' is not a valid duration." in result.output


def test_r2_cli_end_to_end():
    result = CliRunner().invoke(_cmd(), ["--wait", "1h30m"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == repr(timedelta(hours=1, minutes=30))


def test_r5_timedelta_passthrough_and_default():
    td = timedelta(minutes=7)
    assert click.Duration().convert(td, None, None) is td

    @click.command()
    @click.option("--wait", type=click.Duration(), default=timedelta(seconds=5))
    def cli(wait):
        click.echo(repr(wait))

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == repr(timedelta(seconds=5))


def test_r6_help_metavar():
    result = CliRunner().invoke(_cmd(), ["--help"])
    assert result.exit_code == 0
    assert "--wait DURATION" in result.output
