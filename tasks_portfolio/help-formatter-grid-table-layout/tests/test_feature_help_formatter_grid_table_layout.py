import click
from click.testing import CliRunner
import pytest


def test_write_grid_basic_happy_path():
    """Test basic grid rendering with a header and data rows."""
    @click.command()
    def cli():
        formatter = click.HelpFormatter()
        rows = [
            ("Command", "Description"),
            ("foo", "Do the foo thing"),
            ("bar", "Do the bar thing"),
        ]
        formatter.write_grid(rows)
        click.echo(formatter.getvalue())

    runner = CliRunner()
    result = runner.invoke(cli)
    assert result.exit_code == 0
    output = result.output
    assert "Command" in output
    assert "Description" in output
    assert "foo" in output
    assert "bar" in output


def test_write_grid_empty_input():
    """Passing empty rows should produce no output and raise no exception."""
    @click.command()
    def cli():
        formatter = click.HelpFormatter()
        formatter.write_grid([])
        click.echo(f"START:{formatter.getvalue()}:END")

    runner = CliRunner()
    result = runner.invoke(cli)
    assert result.exit_code == 0
    # Should just be newlines or empty value wrapped by markers
    assert "START::END" in result.output or "START:\n:END" in result.output


def test_write_grid_unequal_row_lengths():
    """Rows with varying number of columns should handle missing cells gracefully."""
    @click.command()
    def cli():
        formatter = click.HelpFormatter()
        rows = [
            ("Col1", "Col2", "Col3"),
            ("A",),
            ("B", "C"),
        ]
        formatter.write_grid(rows)
        click.echo(formatter.getvalue())

    runner = CliRunner()
    result = runner.invoke(cli)
    assert result.exit_code == 0
    output = result.output
    assert "Col1" in output
    assert "Col3" in output
    assert "A" in output
    assert "B" in output
    assert "C" in output


def test_write_grid_invalid_parameters():
    """Non-positive values for spacing or width constraints should raise ValueError."""
    @click.command()
    def cli():
        formatter = click.HelpFormatter()
        rows = [("a", "b")]
        # col_spacing must be positive
        formatter.write_grid(rows, col_spacing=0)

    runner = CliRunner()
    result = runner.invoke(cli)
    # The command should fail or raise ValueError inside
    assert result.exit_code != 0
    assert isinstance(result.exception, ValueError)


def test_write_grid_respects_indentation():
    """The rendered grid must respect the current indentation level of the formatter."""
    @click.command()
    def cli():
        formatter = click.HelpFormatter()
        with formatter.section("Options"):
            rows = [
                ("--help", "Show this message and exit."),
                ("--version", "Show the version and exit."),
            ]
            formatter.write_grid(rows, col_spacing=2)
        click.echo(formatter.getvalue())

    runner = CliRunner()
    result = runner.invoke(cli)
    assert result.exit_code == 0
    output = result.output
    # Check that lines inside the section are indented
    lines = output.splitlines()
    indented_lines = [l for l in lines if "--help" in l]
    assert len(indented_lines) == 1
    assert indented_lines[0].startswith("  ")


def test_write_grid_col_max_validation_and_wrapping():
    """Verify col_max validation and cell wrapping within constrained column widths."""
    formatter = click.HelpFormatter(width=40)
    with pytest.raises(ValueError):
        formatter.write_grid([("a", "b")], col_max=0)
    with pytest.raises(ValueError):
        formatter.write_grid([("a", "b")], col_max=[5, -1])

    formatter.write_grid(
        [("key", "this is a very long description that must wrap across multiple lines")],
        col_max=[5, 18],
        col_spacing=2,
    )
    out = formatter.getvalue()
    lines = [l for l in out.splitlines() if l.strip()]
    assert len(lines) >= 2
    assert all(len(l) <= 40 for l in lines)


def test_write_grid_header_divider():
    """Verify header=True renders a distinct divider line below the first row."""
    formatter = click.HelpFormatter(width=60)
    formatter.write_grid(
        [("Name", "Value"), ("alpha", "1"), ("beta", "2")],
        header=True,
    )
    lines = formatter.getvalue().splitlines()
    assert len(lines) >= 4
    assert "Name" in lines[0] and "Value" in lines[0]
    assert "-" in lines[1]