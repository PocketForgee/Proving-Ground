import pathlib

import pytest

import click
from click.testing import CliRunner


def _cli(**path_kwargs):
    @click.command()
    @click.argument("src", type=click.Path(**path_kwargs))
    def cli(src):
        click.echo(f"got {src}")

    return cli


def test_r1_attribute():
    assert click.Path(allowed_extensions=[".json", ".yaml"]).allowed_extensions == (".json", ".yaml")
    assert click.Path().allowed_extensions is None


def test_r1_default_unchanged(tmp_path):
    result = CliRunner().invoke(_cli(), ["notes.anything"])
    assert result.exit_code == 0
    assert result.output == "got notes.anything\n"


@pytest.mark.parametrize("bad", ["json", "yaml"])
def test_r2_extension_must_start_with_dot(bad):
    with pytest.raises(ValueError) as exc:
        click.Path(allowed_extensions=[".toml", bad])
    assert str(exc.value) == f"Path extensions must start with '.': {bad!r}."


@pytest.mark.parametrize(
    "value", ["conf.json", "CONF.JSON", "dir/sub/settings.Yaml", "backup.TAR.GZ"]
)
def test_r3_allowed_case_insensitive(value):
    t = click.Path(allowed_extensions=(".json", ".yaml", ".tar.gz"))
    assert t.convert(value, None, None) == value


def test_r3_checked_before_exists(tmp_path):
    cli = _cli(exists=True, allowed_extensions=[".json"])
    result = CliRunner().invoke(cli, [str(tmp_path / "missing.txt")])
    assert result.exit_code == 2
    assert "does not have an allowed extension (.json)." in result.output
    assert "does not exist" not in result.output


def test_r3_existing_file_still_checked(tmp_path):
    good = tmp_path / "a.json"
    good.write_text("{}")
    bad = tmp_path / "a.txt"
    bad.write_text("")
    cli = _cli(exists=True, allowed_extensions=[".json"])
    assert CliRunner().invoke(cli, [str(good)]).exit_code == 0
    assert CliRunner().invoke(cli, [str(bad)]).exit_code == 2


def test_r3_pathlib_value():
    t = click.Path(allowed_extensions=[".json"], path_type=pathlib.Path)
    assert t.convert(pathlib.Path("x.json"), None, None) == pathlib.Path("x.json")


@pytest.mark.parametrize(
    ("kwargs", "name"),
    [({}, "Path"), ({"dir_okay": False}, "File"), ({"file_okay": False}, "Directory")],
)
def test_r4_message(kwargs, name):
    t = click.Path(allowed_extensions=[".json", ".yml"], **kwargs)
    with pytest.raises(click.BadParameter) as exc:
        t.convert("data.txt", None, None)
    assert exc.value.message == (
        f"{name} 'data.txt' does not have an allowed extension (.json, .yml)."
    )


def test_r4_usage_error_exit_code():
    result = CliRunner().invoke(_cli(allowed_extensions=[".csv"]), ["report.json"])
    assert result.exit_code == 2
    assert "Path 'report.json' does not have an allowed extension (.csv)." in result.output


def test_r4_name_without_extension_rejected():
    with pytest.raises(click.BadParameter):
        click.Path(allowed_extensions=[".json"]).convert("json", None, None)


def test_r5_dash_is_exempt():
    t = click.Path(allowed_extensions=[".json"], allow_dash=True)
    assert t.convert("-", None, None) == "-"
    with pytest.raises(click.BadParameter):
        click.Path(allowed_extensions=[".json"]).convert("-", None, None)
