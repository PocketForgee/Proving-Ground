import pytest

import click
from click.testing import CliRunner


def _cli(**xml_kwargs):
    calls = []

    @click.command()
    @click.option("-j", "--json", "json_", is_flag=True)
    @click.option("--xml", is_flag=True, conflicts_with="json_", **xml_kwargs)
    @click.option("--csv", is_flag=True, conflicts_with=["json_", "xml"])
    @click.option("--name", default="x")
    def cli(json_, xml, csv, name):
        calls.append((json_, xml, csv, name))
        click.echo("ran")

    return cli, calls


def test_r1_attribute_normalised_to_tuple():
    assert click.Option(["--a"], conflicts_with="b").conflicts_with == ("b",)
    assert click.Option(["--a"], conflicts_with=["b", "c"]).conflicts_with == ("b", "c")
    assert click.Option(["--a"]).conflicts_with == ()


def test_r1_decorator_passes_keyword():
    cli, _ = _cli()
    xml = next(p for p in cli.params if p.name == "xml")
    assert xml.conflicts_with == ("json_",)


@pytest.mark.parametrize(
    "args", [["--xml", "--json"], ["--json", "--xml"], ["--xml", "-j"]]
)
def test_r2_conflict_is_usage_error_any_order(args):
    cli, calls = _cli()
    result = CliRunner().invoke(cli, args)
    assert result.exit_code == 2
    assert "Option '--xml' cannot be used together with '-j'." in result.output
    assert calls == []


def test_r2_conflict_declared_on_one_side_only():
    @click.command()
    @click.option("--quiet", is_flag=True)
    @click.option("--verbose", is_flag=True, conflicts_with="quiet")
    def cli(quiet, verbose):
        click.echo("ran")

    result = CliRunner().invoke(cli, ["--quiet", "--verbose"])
    assert result.exit_code == 2
    assert "Option '--verbose' cannot be used together with '--quiet'." in result.output


def test_r3_single_option_and_defaults_are_fine():
    cli, calls = _cli()
    runner = CliRunner()
    assert runner.invoke(cli, ["--xml"]).exit_code == 0
    assert runner.invoke(cli, ["--json", "--name", "y"]).exit_code == 0
    assert runner.invoke(cli, []).exit_code == 0
    assert len(calls) == 3


def test_r3_default_map_does_not_conflict():
    cli, calls = _cli()
    result = CliRunner().invoke(cli, ["--xml"], default_map={"json_": True})
    assert result.exit_code == 0, result.output
    assert calls == [(True, True, False, "x")]


def test_r3_environment_variable_counts_as_explicit():
    cli, calls = _cli(envvar="TOOL_XML")
    result = CliRunner().invoke(cli, ["--json"], env={"TOOL_XML": "1"})
    assert result.exit_code == 2
    assert "Option '--xml' cannot be used together with '-j'." in result.output
    assert calls == []


def test_r4_first_conflict_in_declaration_order():
    cli, calls = _cli()
    result = CliRunner().invoke(cli, ["--csv", "--xml"])
    assert result.exit_code == 2
    # --xml is checked first but its only conflict (--json) is absent, so --csv reports.
    assert "Option '--csv' cannot be used together with '--xml'." in result.output
    result = CliRunner().invoke(cli, ["--csv", "--xml", "--json"])
    assert "Option '--xml' cannot be used together with '-j'." in result.output
    assert calls == []
