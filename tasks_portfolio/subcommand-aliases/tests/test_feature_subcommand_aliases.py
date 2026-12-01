import click
import pytest
from click.testing import CliRunner
from hypothesis import given
from hypothesis import strategies as st


@pytest.fixture
def runner():
    return CliRunner()


def test_command_alias_initialization():
    """Test alias assignment on Command, Group, and decorators."""
    cmd1 = click.Command("foo")
    assert cmd1.aliases == []

    cmd2 = click.Command("bar", aliases=["b", "ba"])
    assert cmd2.aliases == ["b", "ba"]

    @click.command("sub1", aliases=["s1", "sub-one"])
    def sub1():
        pass

    assert sub1.aliases == ["s1", "sub-one"]

    @click.group("grp1", aliases=["g1"])
    def grp1():
        pass

    assert grp1.aliases == ["g1"]

    @grp1.command("sub2", aliases=["s2"])
    def sub2():
        pass

    assert sub2.aliases == ["s2"]

    @grp1.group("subgrp", aliases=["sg"])
    def subgrp():
        pass

    assert subgrp.aliases == ["sg"]


def test_add_command_aliases():
    """Test Group.add_command default aliases and explicit override."""
    grp = click.Group("cli")
    cmd = click.Command("remove", aliases=["rm", "del"])
    grp.add_command(cmd)

    ctx = click.Context(grp)
    assert grp.get_command(ctx, "remove") is cmd
    assert grp.get_command(ctx, "rm") is cmd
    assert grp.get_command(ctx, "del") is cmd

    # Override aliases during add_command
    cmd2 = click.Command("delete", aliases=["del", "d"])
    grp2 = click.Group("cli2")
    grp2.add_command(cmd2, aliases=["erase"])
    ctx2 = click.Context(grp2)

    assert grp2.get_command(ctx2, "delete") is cmd2
    assert grp2.get_command(ctx2, "erase") is cmd2
    assert grp2.get_command(ctx2, "del") is None
    assert grp2.get_command(ctx2, "d") is None


def test_command_execution_via_alias(runner):
    """Test that invoking a command via primary name or alias executes identically."""
    @click.group()
    def cli():
        pass

    @cli.command("remove", aliases=["rm", "del"])
    @click.option("--force", is_flag=True)
    @click.argument("item")
    def remove(force, item):
        click.echo(f"Removing {item} (force={force})")

    res1 = runner.invoke(cli, ["remove", "file.txt", "--force"])
    assert res1.exit_code == 0
    assert res1.output.strip() == "Removing file.txt (force=True)"

    res2 = runner.invoke(cli, ["rm", "file.txt", "--force"])
    assert res2.exit_code == 0
    assert res2.output.strip() == "Removing file.txt (force=True)"

    res3 = runner.invoke(cli, ["del", "file.txt"])
    assert res3.exit_code == 0
    assert res3.output.strip() == "Removing file.txt (force=False)"


def test_alias_precedence(runner):
    """Test that primary command names take precedence over matching aliases."""
    @click.group()
    def cli():
        pass

    @cli.command("rm")
    def rm_primary():
        click.echo("Executed primary RM")

    @cli.command("remove", aliases=["rm"])
    def remove_with_alias():
        click.echo("Executed remove command")

    ctx = click.Context(cli)
    fetched = cli.get_command(ctx, "rm")
    assert fetched is rm_primary

    res = runner.invoke(cli, ["rm"])
    assert res.exit_code == 0
    assert res.output.strip() == "Executed primary RM"


def test_help_formatting_with_aliases(runner):
    """Test help output formatting for commands with and without aliases."""
    @click.group()
    def cli():
        pass

    @cli.command("remove", aliases=["rm", "del"], help="Remove a resource.")
    def remove():
        pass

    @cli.command("list", help="List all resources.")
    def list_cmd():
        pass

    res = runner.invoke(cli, ["--help"])
    assert res.exit_code == 0

    lines = [line.strip() for line in res.output.splitlines() if line.strip()]

    remove_line = next(line for line in lines if line.startswith("remove"))
    list_line = next(line for line in lines if line.startswith("list"))

    assert "remove (rm, del)" in remove_line
    assert "Remove a resource." in remove_line

    assert list_line.startswith("list")
    assert "(" not in list_line


def test_shell_completion_with_aliases():
    """Test shell_complete candidate resolution for primary names and aliases."""
    @click.group()
    def cli():
        pass

    @cli.command("remove", aliases=["rm", "del"], help="Remove resource")
    def remove():
        pass

    @cli.command("run", help="Run task")
    def run():
        pass

    ctx = click.Context(cli)

    completions_r = cli.shell_complete(ctx, "r")
    comp_map_r = {item.value: item.help for item in completions_r}

    assert "remove" in comp_map_r
    assert comp_map_r["remove"] == "Remove resource"
    assert "run" in comp_map_r
    assert comp_map_r["run"] == "Run task"
    assert "rm" in comp_map_r
    assert comp_map_r["rm"] == "Remove resource"
    assert "del" not in comp_map_r

    completions_d = cli.shell_complete(ctx, "d")
    comp_map_d = {item.value: item.help for item in completions_d}
    assert "del" in comp_map_d
    assert comp_map_d["del"] == "Remove resource"


def test_list_commands_only_primary_names():
    """Test that Group.list_commands returns only sorted primary command names."""
    @click.group()
    def cli():
        pass

    @cli.command("remove", aliases=["rm", "del"])
    def remove():
        pass

    @cli.command("add", aliases=["a"])
    def add():
        pass

    ctx = click.Context(cli)
    cmds = cli.list_commands(ctx)
    assert cmds == ["add", "remove"]


def test_alias_validation_and_deduplication():
    """Test non-string rejection, deduplication, and empty string handling for aliases."""
    with pytest.raises(TypeError):
        click.Command("test", aliases=[123])

    with pytest.raises(TypeError):
        click.Command("test", aliases=["valid", None])

    # Deduplication check
    cmd_dups = click.Command("test_dups", aliases=["rm", "rm", "del", "del"])
    assert cmd_dups.aliases == ["rm", "del"]

    # Empty string check
    try:
        cmd_empty = click.Command("test_empty", aliases=[""])
        assert "" not in cmd_empty.aliases
    except ValueError:
        pass


@given(st.lists(st.text(min_size=1), min_size=1))
def test_hypothesis_alias_deduplication(aliases):
    """Property test verifying alias list invariants."""
    cmd = click.Command("cmd", aliases=aliases)
    assert isinstance(cmd.aliases, list)
    assert len(cmd.aliases) <= len(aliases)
    assert len(cmd.aliases) == len(set(aliases))
    for a in cmd.aliases:
        assert isinstance(a, str)
        assert a in aliases