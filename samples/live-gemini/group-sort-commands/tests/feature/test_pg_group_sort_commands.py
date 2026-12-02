"""Hidden feature tests for the sort_commands Group setting."""

import click
from click.testing import CliRunner


def test_r1_default_attribute_and_init():
    g_default = click.Group()
    assert g_default.sort_commands is True

    g_custom = click.Group(sort_commands=False)
    assert g_custom.sort_commands is False


def test_r2_sort_commands_true_alphabetical():
    @click.group(sort_commands=True)
    def cli():
        pass

    @cli.command()
    def zebra():
        pass

    @cli.command()
    def alpha():
        pass

    @cli.command()
    def beta():
        pass

    with click.Context(cli) as ctx:
        assert cli.list_commands(ctx) == ["alpha", "beta", "zebra"]

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0
    alpha_pos = result.output.find("alpha")
    beta_pos = result.output.find("beta")
    zebra_pos = result.output.find("zebra")

    assert alpha_pos != -1 and beta_pos != -1 and zebra_pos != -1
    assert alpha_pos < beta_pos < zebra_pos


def test_r3_sort_commands_false_declaration_order():
    @click.group(sort_commands=False)
    def cli():
        pass

    @cli.command()
    def zebra():
        pass

    @cli.command()
    def alpha():
        pass

    @cli.command()
    def beta():
        pass

    with click.Context(cli) as ctx:
        assert cli.list_commands(ctx) == ["zebra", "alpha", "beta"]

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0
    zebra_pos = result.output.find("zebra")
    alpha_pos = result.output.find("alpha")
    beta_pos = result.output.find("beta")

    assert zebra_pos != -1 and alpha_pos != -1 and beta_pos != -1
    assert zebra_pos < alpha_pos < beta_pos


def test_r4_command_collection_sort_commands():
    @click.group(sort_commands=False)
    def g1():
        pass

    @g1.command()
    def zebra():
        pass

    @g1.command()
    def alpha():
        pass

    @click.group(sort_commands=False)
    def g2():
        pass

    @g2.command()
    def beta():
        pass

    @g2.command()
    def alpha():
        pass

    cc_unsorted = click.CommandCollection(sources=[g1, g2], sort_commands=False)
    assert cc_unsorted.sort_commands is False

    with click.Context(cc_unsorted) as ctx:
        assert cc_unsorted.list_commands(ctx) == ["zebra", "alpha", "beta"]

    cc_sorted = click.CommandCollection(sources=[g1, g2], sort_commands=True)
    assert cc_sorted.sort_commands is True

    with click.Context(cc_sorted) as ctx:
        assert cc_sorted.list_commands(ctx) == ["alpha", "beta", "zebra"]


def test_r5_decorators_forward_sort_commands():
    @click.group(sort_commands=False)
    def parent():
        pass

    @parent.group(sort_commands=False)
    def child():
        pass

    @child.command()
    def delta():
        pass

    @child.command()
    def charlie():
        pass

    assert parent.sort_commands is False
    assert child.sort_commands is False

    with click.Context(child) as ctx:
        assert child.list_commands(ctx) == ["delta", "charlie"]
