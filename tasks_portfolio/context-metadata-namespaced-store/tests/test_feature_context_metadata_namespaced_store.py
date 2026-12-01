import click
from click.testing import CliRunner
from hypothesis import given, strategies as st


def test_set_and_get_meta_basic():
    """Test basic setting and getting of namespaced metadata on Context."""
    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.set_meta("plugin_a", "timeout", 30)
        val = ctx.get_meta("plugin_a", "timeout")
        click.echo(f"timeout:{val}")

    runner = CliRunner()
    result = runner.invoke(cli)
    assert result.exit_code == 0
    assert result.output.strip() == "timeout:30"


def test_get_meta_non_existent_returns_default():
    """Test that getting a non-existent namespace or key returns the default value without error."""
    @click.command()
    @click.pass_context
    def cli(ctx):
        val1 = ctx.get_meta("non_existent", "key", "fallback")
        ctx.set_meta("plugin_a", "existing", 10)
        val2 = ctx.get_meta("plugin_a", "non_existent_key", 99)
        click.echo(f"val1:{val1},val2:{val2}")

    runner = CliRunner()
    result = runner.invoke(cli)
    assert result.exit_code == 0
    assert result.output.strip() == "val1:fallback,val2:99"


def test_ensure_meta_value_and_callable():
    """Test ensure_meta behavior with static defaults and callable factories."""
    @click.command()
    @click.pass_context
    def cli(ctx):
        # 1. Ensure non-existent key with static default
        v1 = ctx.ensure_meta("ns", "k1", "default_val")
        # 2. Ensure existing key ignores default
        v2 = ctx.ensure_meta("ns", "k1", "other_val")
        # 3. Ensure with a callable factory (e.g., list)
        v3 = ctx.ensure_meta("ns", "items", list)
        # Calling again should return the same list instance, not a new one
        v3.append(42)
        v4 = ctx.ensure_meta("ns", "items", list)
        
        click.echo(f"v1:{v1},v2:{v2},items:{v4}")

    runner = CliRunner()
    result = runner.invoke(cli)
    assert result.exit_code == 0
    assert result.output.strip() == "v1:default_val,v2:default_val,items:[42]"


def test_backward_compatibility_ctx_meta():
    """Test that direct access, iteration, and mutation of ctx.meta still work alongside the new methods."""
    @click.command()
    @click.pass_context
    def cli(ctx):
        # Direct mutation
        ctx.meta["direct_key"] = "direct_val"
        
        # Namespaced method interaction
        ctx.set_meta("ns", "key", "ns_val")
        
        # Verify direct access works
        d_val = ctx.meta["direct_key"]
        
        # Verify namespace dictionary is stored inside ctx.meta under "ns"
        ns_dict = ctx.meta["ns"]
        
        click.echo(f"direct:{d_val},ns_key:{ns_dict.get('key')}")

    runner = CliRunner()
    result = runner.invoke(cli)
    assert result.exit_code == 0
    assert result.output.strip() == "direct:direct_val,ns_key:ns_val"


def test_non_hashable_key_raises_error():
    """Test that passing non-hashable types as keys raises standard Python hashing errors."""
    @click.command()
    @click.pass_context
    def cli(ctx):
        try:
            ctx.set_meta("ns", ["not", "hashable"], "value")
        except TypeError:
            click.echo("caught_type_error")

    runner = CliRunner()
    result = runner.invoke(cli)
    assert result.exit_code == 0
    assert result.output.strip() == "caught_type_error"


@given(
    namespace=st.text(min_size=1),
    key=st.text(min_size=1),
    value=st.integers()
)
def test_hypothesis_meta_roundtrip(namespace, key, value):
    """Property-based test for setting and getting metadata across arbitrary namespaces and keys."""
    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.set_meta(namespace, key, value)
        retrieved = ctx.get_meta(namespace, key)
        assert retrieved == value

    runner = CliRunner()
    result = runner.invoke(cli)
    assert result.exit_code == 0