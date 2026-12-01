import click
from click.testing import CliRunner
import pytest


def test_finalizer_basic_execution():
    """Verify that a single registered finalizer executes upon context exit."""
    executed = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.add_finalizer(lambda: executed.append("finalizer"))
        click.echo("command running")

    result = CliRunner().invoke(cli)
    assert result.exit_code == 0
    assert result.output == "command running\n"
    assert executed == ["finalizer"]


def test_finalizer_lifo_order():
    """Verify that multiple finalizers execute in Last-In, First-Out (LIFO) order."""
    execution_order = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.add_finalizer(lambda: execution_order.append("first"))
        ctx.add_finalizer(lambda: execution_order.append("second"))
        ctx.add_finalizer(lambda: execution_order.append("third"))

    result = CliRunner().invoke(cli)
    assert result.exit_code == 0
    assert execution_order == ["third", "second", "first"]


def test_finalizer_executes_on_exception():
    """Verify that finalizers execute even if the command raises an unhandled exception."""
    executed = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.add_finalizer(lambda: executed.append("cleaned_up"))
        raise ValueError("boom")

    result = CliRunner().invoke(cli)
    assert result.exit_code != 0
    assert executed == ["cleaned_up"]


def test_nested_contexts_independent_finalizers():
    """Verify that nested contexts manage independent finalizer queues."""
    execution_log = []

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.add_finalizer(lambda: execution_log.append("parent"))

    @cli.command()
    @click.pass_context
    def sub(ctx):
        ctx.add_finalizer(lambda: execution_log.append("child"))

    result = CliRunner().invoke(cli, ["sub"])
    assert result.exit_code == 0
    # Child context exits before parent context
    assert execution_log == ["child", "parent"]


def test_empty_finalizer_list():
    """Verify that exiting a context with zero finalizers proceeds silently."""
    @click.command()
    @click.pass_context
    def cli(ctx):
        click.echo("no finalizers here")

    result = CliRunner().invoke(cli)
    assert result.exit_code == 0
    assert result.output == "no finalizers here\n"


def test_multiple_finalizers_exception_robustness():
    """Verify that if a finalizer raises an exception, subsequent finalizers still run."""
    executed = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.add_finalizer(lambda: executed.append("last"))
        ctx.add_finalizer(lambda: (_ for _ in ()).throw(RuntimeError("fail finalizer")))
        ctx.add_finalizer(lambda: executed.append("first"))

    result = CliRunner().invoke(cli)
    assert result.exit_code != 0
    # LIFO: "first" runs, then failing finalizer raises, but "last" must still run.
    assert "first" in executed
    assert "last" in executed