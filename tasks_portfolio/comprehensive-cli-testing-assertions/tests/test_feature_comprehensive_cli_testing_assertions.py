import json
import re
import click
from click.testing import CliRunner
import pytest

@click.command()
@click.option('--name', default='World')
def hello(name):
    click.echo(f"Hello, {name}!")

@click.command()
def fail_cmd():
    click.echo("Something went wrong", err=True)
    raise click.exceptions.ClickException("Fatal error")

@click.command()
@click.option('--code', type=int, default=0)
def exit_code_cmd(code):
    raise click.exceptions.Exit(code)

@click.command()
def json_cmd():
    click.echo(json.dumps({"status": "success", "items": [1, 2, 3]}))

@click.command()
def malformed_json_cmd():
    click.echo("Not a JSON string {")


def test_assert_success_happy_path():
    runner = CliRunner()
    result = runner.invoke(hello, ["--name", "Alice"])
    result.assert_success()


def test_assert_success_failure_raises_assertion_error():
    runner = CliRunner()
    result = runner.invoke(fail_cmd)
    with pytest.raises(AssertionError):
        result.assert_success()


def test_assert_exit_code():
    runner = CliRunner()
    result = runner.invoke(exit_code_cmd, ["--code", "42"])
    result.assert_exit_code(42)

    with pytest.raises(AssertionError):
        result.assert_exit_code(0)


def test_output_contains_and_equals():
    runner = CliRunner()
    result = runner.invoke(hello, ["--name", "Bob"])
    
    result.assert_output_contains("Hello, Bob!")
    result.assert_output_equals("Hello, Bob!\n")

    with pytest.raises(AssertionError):
        result.assert_output_contains("Nonexistent Substring")

    with pytest.raises(AssertionError):
        result.assert_output_equals("Wrong output")


def test_assert_output_match():
    runner = CliRunner()
    result = runner.invoke(hello, ["--name", "Charlie"])
    
    result.assert_output_match(r"Hello,\s+Charlie!")
    result.assert_output_match(re.compile(r"Charlie"))

    with pytest.raises(AssertionError):
        result.assert_output_match(r"Goodbye,\s+Charlie!")


def test_assert_json_output():
    runner = CliRunner()
    
    # Happy path without expected param
    result = runner.invoke(json_cmd)
    parsed = result.assert_json_output()
    assert parsed["status"] == "success"

    # Happy path with expected param matching
    result.assert_json_output({"status": "success", "items": [1, 2, 3]})

    # Mismatch with expected param
    with pytest.raises(AssertionError):
        result.assert_json_output({"status": "failure"})


def test_assert_json_output_malformed():
    runner = CliRunner()
    result = runner.invoke(malformed_json_cmd)
    
    with pytest.raises(AssertionError):
        result.assert_json_output()