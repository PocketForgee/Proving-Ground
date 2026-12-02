import click
from click.testing import CliRunner


def _cli(**group_kwargs):
    log = []

    @click.group(default_command="status", **group_kwargs)
    @click.option("--verbose", is_flag=True)
    @click.pass_context
    def cli(ctx, verbose):
        log.append(("group", verbose, ctx.invoked_subcommand))

    @cli.command()
    @click.option("--short", is_flag=True)
    def status(short):
        log.append(("status", short))
        click.echo("status ran")

    @cli.command()
    def push():
        log.append(("push",))
        click.echo("push ran")

    return cli, log


def test_r1_attribute():
    assert click.Group("g", default_command="run").default_command == "run"
    assert click.Group("g").default_command is None

    @click.group()
    def top():
        pass

    @top.group(default_command="list")
    def sub():
        pass

    assert sub.default_command == "list"


def test_r2_default_runs_with_group_options():
    cli, log = _cli()
    result = CliRunner().invoke(cli, ["--verbose"])
    assert result.exit_code == 0, result.output
    assert result.output == "status ran\n"
    assert log == [("group", True, "status"), ("status", False)]


def test_r2_chain_mode():
    @click.group(chain=True, default_command="build", result_callback=None)
    def cli():
        pass

    @cli.command()
    def build():
        click.echo("build ran")
        return "b"

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "build ran\n"


def test_r3_no_args_runs_default():
    cli, log = _cli()
    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert log == [("group", False, "status"), ("status", False)]


def test_r3_explicit_no_args_is_help():
    cli, log = _cli(no_args_is_help=True)
    result = CliRunner().invoke(cli, [])
    assert "Usage:" in result.output
    assert log == []


def test_r4_unknown_default_command():
    @click.group(default_command="nope")
    def cli():
        pass

    @cli.command()
    def real():
        pass

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 2
    assert "No such command 'nope'." in result.output


def test_r5_explicit_subcommand_unchanged():
    cli, log = _cli()
    result = CliRunner().invoke(cli, ["push"])
    assert result.exit_code == 0, result.output
    assert result.output == "push ran\n"
    assert log == [("group", False, "push"), ("push",)]
    result = CliRunner().invoke(cli, ["status", "--short"])
    assert log[-1] == ("status", True)


def test_r5_precedence_over_invoke_without_command():
    cli, log = _cli(invoke_without_command=True)
    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert log == [("group", False, "status"), ("status", False)]


def test_r6_usage_metavar():
    cli, _ = _cli()
    result = CliRunner().invoke(cli, ["--help"])
    assert "Usage: cli [OPTIONS] [COMMAND] [ARGS]..." in result.output

    @click.group(chain=True, default_command="a")
    def chained():
        pass

    result = CliRunner().invoke(chained, ["--help"])
    assert "Usage: chained [OPTIONS] [COMMAND1] [ARGS]... [COMMAND2 [ARGS]...]..." in (
        result.output
    )

    @click.group(default_command="a", subcommand_metavar="ACTION")
    def custom():
        pass

    result = CliRunner().invoke(custom, ["--help"])
    assert "Usage: custom [OPTIONS] ACTION" in result.output
