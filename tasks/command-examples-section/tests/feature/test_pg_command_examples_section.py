import click
from click.testing import CliRunner


def _hello(**kwargs):
    @click.command(**kwargs)
    @click.option("--name")
    @click.option("--shout", is_flag=True)
    def hello(name, shout):
        pass

    return hello


def _help(cmd, args=("--help",)):
    result = CliRunner().invoke(cmd, list(args))
    assert result.exit_code == 0, result.output
    return result.output


def test_r1_attribute_is_list():
    cmd = click.Command("x", examples=("a", ("b", "desc")))
    assert cmd.examples == ["a", ("b", "desc")]
    assert click.Command("x").examples == []
    assert click.Group("g", examples=["--v"]).examples == ["--v"]


def test_r1_decorators_accept_examples():
    @click.group(examples=["sub"])
    def cli():
        pass

    @cli.command(examples=[("--n 1", "One.")])
    def sub(n=None):
        pass

    assert cli.examples == ["sub"]
    assert sub.examples == [("--n 1", "One.")]


def test_r2_section_position():
    out = _help(_hello(examples=["--name Bob"], epilog="See the docs."))
    assert "Examples:\n" in out
    assert out.index("Options:") < out.index("Examples:") < out.index("See the docs.")


def test_r2_group_section_after_commands():
    @click.group(examples=["sync --dry-run"])
    def cli():
        pass

    @cli.command()
    def sync():
        pass

    out = _help(cli)
    assert out.index("Commands:") < out.index("Examples:")
    assert out.endswith("Examples:\n  $ cli sync --dry-run\n")


def test_r2_no_examples_no_section():
    assert "Examples" not in _help(_hello())
    assert "Examples" not in _help(_hello(examples=[]))


def test_r3_exact_lines_and_command_path():
    out = _help(_hello(examples=["--name Bob", ""]))
    assert out.endswith("Examples:\n  $ hello --name Bob\n  $ hello\n")


def test_r3_subcommand_uses_full_path():
    @click.group()
    def cli():
        pass

    @cli.command(examples=["--force a b"])
    def rm():
        pass

    out = _help(cli, ["rm", "--help"])
    assert "\n  $ cli rm --force a b\n" in out


def test_r3_long_arguments_not_wrapped():
    args = " ".join(f"--name n{i}" for i in range(20))
    out = _help(_hello(examples=[args]))
    assert f"\n  $ hello {args}\n" in out


def test_r4_description_indented_and_wrapped():
    desc = "Greet a person loudly. " * 8
    out = _help(_hello(examples=[("--name Ann --shout", desc.strip())]))
    block = out.split("Examples:\n", 1)[1].splitlines()
    assert block[0] == "  $ hello --name Ann --shout"
    assert len(block) > 2
    for line in block[1:]:
        assert line.startswith("    ") and not line.startswith("     ")
        assert len(line) <= 80
    assert " ".join(l.strip() for l in block[1:]) == desc.strip()


def test_r5_order_preserved():
    out = _help(_hello(examples=["--name b", ("--name a", "First."), "--name c"]))
    assert out.endswith(
        "Examples:\n  $ hello --name b\n  $ hello --name a\n    First.\n"
        "  $ hello --name c\n"
    )
