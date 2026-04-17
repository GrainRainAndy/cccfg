"""Typer app and command definitions for cccfg."""

import os

import typer

from cccfg import config, env, ui

app = typer.Typer(
    name="cccfg",
    help=(
        "Switch Claude Code API configurations in one command.\n\n"
        "Examples:\n"
        "  cccfg add work --key sk-xxx --url https://api.anthropic.com --model claude-opus-4-6\n"
        "  cccfg use work\n"
        "  cccfg status"
    ),
    add_completion=False,
    no_args_is_help=True,
    rich_markup_mode=None,
)


@app.command()
def init():
    """Install shell integration in PowerShell profile files."""
    profile_paths = env.find_profile_paths()
    updated_paths: list[str] = []
    existing_paths: list[str] = []

    for profile_path in profile_paths:
        success = env.install_wrapper(profile_path)
        if success:
            updated_paths.append(profile_path)
        else:
            existing_paths.append(profile_path)

    for profile_path in updated_paths:
        ui.console.print(f"cccfg wrapper installed to: {profile_path}")

    for profile_path in existing_paths:
        ui.console.print(
            f"cccfg wrapper is already installed in {profile_path}",
            style="yellow",
        )

    ui.console.print(
        "Restart your terminal or run '. $PROFILE.CurrentUserAllHosts' to activate."
    )


@app.command()
def list():
    """List all available configurations."""
    profiles, active = config.list_profiles()
    ui.console.print("Active environment is marked with '*'")
    ui.print_profiles_table(profiles, active)


@app.command()
def add(
    name: str | None = typer.Argument(None, help="Configuration name."),
    key: str | None = typer.Option(None, "--key", "-k", help="API key."),
    url: str | None = typer.Option(None, "--url", "-u", help="Base URL."),
    model: str | None = typer.Option(None, "--model", "-m", help="Model ID."),
    from_profile: str | None = typer.Option(None, "--from", help="Inherited API Key and Base URL from existing configuration."),
):
    """Create a configuration (interactive, or copy mode)."""

    # Copy mode
    if from_profile:
        if not name:
            ui.console.print("Error: Configuration name is required in copy mode.", style="red")
            raise typer.Exit(1)
        src = config.get_profile(from_profile)
        if src is None:
            ui.console.print(f"Error: Configuration '{from_profile}' not found.", style="red")
            raise typer.Exit(1)
        clone_key = key or src["key"]
        clone_url = url or src["url"]
        clone_model = model
        if not clone_model:
            ui.console.print("You should specify a model when using --from.")
            clone_model = ui.prompt_text("Model")
            if not clone_model:
                ui.console.print("Error: Model ID is required.", style="red")
                raise typer.Exit(1)
        config.set_profile(name, clone_key, clone_url, clone_model)
        ui.console.print(f"Configuration '{name}' created.")
        if key is None and url is None:
            ui.console.print(f"(Inherited API Key and Base URL from '{from_profile}')")
        return

    # Interactive mode
    if name and config.profile_exists(name):
        ui.console.print(f"Error: Configuration '{name}' already exists.", style="red")
        raise typer.Exit(1)

    if not name:
        name = ui.prompt_text("Name")
        if not name:
            ui.console.print("Error: Configuration name is required.", style="red")
            raise typer.Exit(1)
        if config.profile_exists(name):
            ui.console.print(f"Error: Configuration '{name}' already exists.", style="red")
            raise typer.Exit(1)

    if not key:
        key = ui.prompt_text("API Key")
        if not key:
            ui.console.print("Error: API Key is required.", style="red")
            raise typer.Exit(1)

    if not url:
        url = ui.prompt_text("Base URL", default="https://api.anthropic.com")
        if not url:
            ui.console.print("Error: Base URL is required.", style="red")
            raise typer.Exit(1)

    if not model:
        model = ui.prompt_text("Model")
        if not model:
            ui.console.print("Error: Model ID is required.", style="red")
            raise typer.Exit(1)

    config.set_profile(name, key, url, model)
    ui.console.print(f"Configuration '{name}' created.")


@app.command()
def use(name: str):
    """Switch to a configuration and update environment variables."""
    profile = config.get_profile(name)
    if profile is None:
        ui.console.print(f"Error: Configuration '{name}' not found.", style="red")
        raise typer.Exit(1)

    config.set_active(name)
    script = env.generate_use_script(
        name, profile["key"], profile["url"], profile["model"]
    )
    # Always print the script so the PowerShell wrapper can execute it
    typer.echo(script)


@app.command()
def status():
    """Show active configuration and env variable match status."""
    active = config.get_active_profile()
    if active is None:
        ui.console.print("No active configuration. Use 'cccfg use <name>' to activate one.")
        raise typer.Exit(1)

    profile = config.get_profile(active)
    if profile is None:
        ui.console.print(f"Error: Active configuration '{active}' not found.", style="red")
        raise typer.Exit(1)

    terminal_vars = {
        "ANTHROPIC_MODEL": os.environ.get("ANTHROPIC_MODEL"),
        "ANTHROPIC_BASE_URL": os.environ.get("ANTHROPIC_BASE_URL"),
        "ANTHROPIC_API_KEY": os.environ.get("ANTHROPIC_API_KEY"),
    }

    config_values = {
        "ANTHROPIC_MODEL": profile.get("model", ""),
        "ANTHROPIC_BASE_URL": profile.get("url", ""),
        "ANTHROPIC_API_KEY": profile.get("key", ""),
    }

    ui.print_status_table(active, terminal_vars, config_values)


@app.command()
def remove(name: str):
    """Delete a configuration."""
    if not config.profile_exists(name):
        ui.console.print(f"Error: Configuration '{name}' not found.", style="red")
        raise typer.Exit(1)

    active = config.get_active_profile()
    if name == active:
        ui.console.print(f"Warning: '{name}' is currently active.", style="yellow")
        if not ui.confirm("Are you sure you want to remove it?"):
            ui.console.print("Operation cancelled.")
            raise typer.Exit(0)

    config.remove_profile(name)
    ui.console.print(f"Configuration '{name}' removed.")
    ui.console.print(
        "Note: Current terminal variables are unchanged. Use 'cccfg use <name>' to switch."
    )


# Internal wrapper command (not exposed to users)
@app.command(name="_wrapper", hidden=True)
def _wrapper(args: str):
    """Internal command used by the PowerShell wrapper function."""
    # Re-parse the args string as sys.argv for the main app
    # This is called by PowerShell with all args as a single string
    parts = args.split()
    if not parts:
        # Fallback: just show help
        typer.echo("")
        return

    # For the `use` command, we need to execute the logic and output PS script
    # For other commands, we just output text
    if parts[0] == "use":
        if len(parts) < 2:
            typer.echo("Error: Configuration name required.", style="red")
            return
        profile = config.get_profile(parts[1])
        if profile is None:
            typer.echo(f"Error: Configuration '{parts[1]}' not found.")
            return
        config.set_active(parts[1])
        script = env.generate_use_script(
            parts[1], profile["key"], profile["url"], profile["model"]
        )
        typer.echo(script)
    elif parts[0] == "list":
        profiles, active = config.list_profiles()
        import io
        from rich.console import Console as RichConsole
        from rich.table import Table

        output = io.StringIO()
        rich = RichConsole(file=output, width=120, force_terminal=False)
        rich.print("Active environment is marked with '*'")
        table = Table(show_header=True, header_style="bold", show_edge=False)
        table.add_column("NAME")
        table.add_column("MODEL")
        table.add_column("BASE URL")
        table.add_column("API KEY")
        for pname, data in profiles.items():
            prefix = "* " if pname == active else "  "
            display_name = f"{prefix}{pname}"
            model = data.get("model", "")
            url = data.get("url", "")
            key = ui.mask_key(data.get("key", ""))
            if len(url) > 40:
                display_url = url[:37] + "..."
            else:
                display_url = url
            table.add_row(display_name, model, display_url, key)
        rich.print(table)
        typer.echo(output.getvalue().rstrip())
    elif parts[0] == "status":
        active = config.get_active_profile()
        if active is None:
            typer.echo("No active configuration. Use 'ccfg use <name>' to activate one.")
            return
        profile = config.get_profile(active)
        if profile is None:
            typer.echo(f"Error: Active configuration '{active}' not found.")
            return
        terminal_vars = {
            "ANTHROPIC_MODEL": os.environ.get("ANTHROPIC_MODEL"),
            "ANTHROPIC_BASE_URL": os.environ.get("ANTHROPIC_BASE_URL"),
            "ANTHROPIC_API_KEY": os.environ.get("ANTHROPIC_API_KEY"),
        }
        config_values = {
            "ANTHROPIC_MODEL": profile.get("model", ""),
            "ANTHROPIC_BASE_URL": profile.get("url", ""),
            "ANTHROPIC_API_KEY": profile.get("key", ""),
        }
        import io
        from rich.console import Console as RichConsole

        output = io.StringIO()
        rich = RichConsole(file=output, width=120, force_terminal=False)
        rich.print(f"Active Configuration: {active}")
        rich.print("Current Terminal Variables:")
        var_names = ["ANTHROPIC_MODEL", "ANTHROPIC_BASE_URL", "ANTHROPIC_API_KEY"]
        max_name_len = max(len(v) for v in var_names)
        all_match = True
        for var_name in var_names:
            config_val = config_values.get(var_name, "")
            terminal_val = terminal_vars.get(var_name, "")
            if var_name == "ANTHROPIC_API_KEY":
                display_terminal = ui.mask_key(terminal_val or "")
                display_config = ui.mask_key(config_val or "")
            else:
                display_terminal = terminal_val or ""
                display_config = config_val or ""
            matched = terminal_val == config_val if config_val else False
            status_text = "(Match)" if matched else "(Mismatch)"
            if not matched:
                all_match = False
            padded_name = f"{var_name:<{max_name_len}}"
            rich.print(f"{padded_name} : {display_terminal:<40} {status_text}")
        rich.print()
        if all_match:
            rich.print("Status: Ready. Claude Code is configured properly.", style="green")
        else:
            rich.print("Status: Mismatch detected. Terminal variables differ from active configuration.", style="yellow")
        typer.echo(output.getvalue().rstrip())
    else:
        # For other commands, just delegate to the normal CLI
        typer.echo("")


if __name__ == "__main__":
    app()
