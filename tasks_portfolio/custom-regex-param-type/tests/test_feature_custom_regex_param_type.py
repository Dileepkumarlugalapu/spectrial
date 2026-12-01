import re
import click
from click.testing import CliRunner


def test_regex_basic_match():
    """Test basic successful matching of a RegEx parameter."""
    @click.command()
    @click.option("--code", type=click.RegEx(r"^[A-Z]{3}-\d{4}$"))
    def cli(code):
        click.echo(f"Code: {code}")

    runner = CliRunner()
    result = runner.invoke(cli, ["--code", "ABC-1234"])
    assert result.exit_code == 0
    assert result.output.strip() == "Code: ABC-1234"


def test_regex_validation_failure():
    """Test that invalid input raises a BadParameter error."""
    @click.command()
    @click.option("--code", type=click.RegEx(r"^[A-Z]{3}-\d{4}$"))
    def cli(code):
        click.echo(f"Code: {code}")

    runner = CliRunner()
    result = runner.invoke(cli, ["--code", "abc-1234"])
    assert result.exit_code != 0
    assert "Error" in result.output


def test_regex_compiled_pattern_and_flags():
    """Test passing a pre-compiled regex pattern and handling flags validation."""
    compiled = re.compile(r"abc", re.IGNORECASE)

    @click.command()
    @click.option("--val", type=click.RegEx(compiled))
    def cli(val):
        click.echo(f"Val: {val}")

    runner = CliRunner()
    result = runner.invoke(cli, ["--val", "ABC"])
    assert result.exit_code == 0
    assert result.output.strip() == "Val: ABC"

    # Passing explicit flags alongside a compiled pattern should raise ValueError during init
    try:
        click.RegEx(compiled, flags=re.IGNORECASE)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError when passing flags with a compiled pattern.")


def test_regex_capture_groups():
    """Test single group, named group, and tuple group extraction."""
    @click.command()
    @click.option("--single", type=click.RegEx(r"(?P<letter>[A-Z])-(?P<num>\d+)", group=1))
    @click.option("--named", type=click.RegEx(r"(?P<letter>[A-Z])-(?P<num>\d+)", group="num"))
    @click.option("--tuple-group", type=click.RegEx(r"([A-Z])-(\d+)", group=(1, 2)))
    def cli(single, named, tuple_group):
        click.echo(f"Single: {single}")
        click.echo(f"Named: {named}")
        click.echo(f"Tuple: {tuple_group}")

    runner = CliRunner()
    result = runner.invoke(cli, ["--single", "A-99", "--named", "B-88", "--tuple-group", "C-77"])
    assert result.exit_code == 0
    assert "Single: A" in result.output
    assert "Named: 88" in result.output
    assert "Tuple: ('C', '77')" in result.output


def test_regex_missing_group_error():
    """Test that requesting a non-existent capture group safely converts to BadParameter."""
    @click.command()
    @click.option("--val", type=click.RegEx(r"([A-Z])", group=5))
    def cli(val):
        click.echo(f"Val: {val}")

    runner = CliRunner()
    result = runner.invoke(cli, ["--val", "A"])
    assert result.exit_code != 0
    assert "Error" in result.output