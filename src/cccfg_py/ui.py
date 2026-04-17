"""Rich table formatting and prompts."""

from rich.console import Console
from rich.table import Table

console = Console()


def mask_key(key: str, visible_prefix: int = 3, visible_suffix: int = 4) -> str:
    """Partially hide an API key, showing only a few leading and trailing chars."""
    if len(key) <= visible_prefix + visible_suffix + 3:
        return key[:visible_prefix] + "***" + key[-visible_suffix:]
    return key[:visible_prefix] + "***" + key[-visible_suffix:]


def print_profiles_table(profiles: dict, active: str | None) -> None:
    """Print all profiles in a Rich table."""
    if not profiles:
        console.print("No configurations found. Use 'cccfg add' to create one.")
        return

    table = Table(show_header=True, header_style="bold", show_edge=False)
    table.add_column("NAME")
    table.add_column("MODEL")
    table.add_column("BASE URL")
    table.add_column("API KEY")

    # Compute column widths for nice alignment
    for name, data in profiles.items():
        prefix = "* " if name == active else "  "
        display_name = f"{prefix}{name}"
        model = data.get("model", "")
        url = data.get("url", "")
        key = mask_key(data.get("key", ""))

        # Truncate URL for display if too long
        if len(url) > 40:
            display_url = url[:37] + "..."
        else:
            display_url = url

        table.add_row(display_name, model, display_url, key)

    console.print(table)


def prompt_text(message: str, default: str | None = None) -> str:
    """Prompt the user for text input with an optional default value."""
    if default:
        message = f"{message} [default: {default}]"
    value = console.input(f"{message}: ")
    if not value.strip() and default:
        return default
    return value.strip()


def confirm(message: str, default: bool = False) -> bool:
    """Prompt the user for a yes/no confirmation."""
    default_str = "[Y/n]" if default else "[y/N]"
    value = console.input(f"{message} [{default_str}]: ")
    return value.strip().lower() in ("y", "yes")


def print_status_table(
    active_name: str | None,
    terminal_vars: dict[str, str | None],
    config_values: dict[str, str | None],
) -> None:
    """Print the status comparison between active profile and terminal env vars."""
    if active_name is None:
        console.print("No active profile. Use 'cccfg use <name>' to activate one.")
        return

    console.print(f"Active Profile: {active_name}")
    console.print("Current Terminal Variables:")

    # Compute alignment
    var_names = ["ANTHROPIC_MODEL", "ANTHROPIC_BASE_URL", "ANTHROPIC_API_KEY"]
    max_name_len = max(len(v) for v in var_names)

    all_match = True
    for var_name in var_names:
        config_val = config_values.get(var_name, "")
        terminal_val = terminal_vars.get(var_name, "")

        if var_name == "ANTHROPIC_API_KEY":
            display_terminal = mask_key(terminal_val or "")
            display_config = mask_key(config_val or "")
        else:
            display_terminal = terminal_val or ""
            display_config = config_val or ""

        matched = terminal_val == config_val if config_val else False
        status = "(Match)" if matched else "(Mismatch)"
        if not matched:
            all_match = False

        padded_name = f"{var_name:<{max_name_len}}"
        console.print(f"{padded_name} : {display_terminal:<40} {status}")

    console.print()
    if all_match:
        console.print(
            "Status: Ready. Claude Code is configured properly.", style="green"
        )
    else:
        console.print(
            "Status: Mismatch detected. Terminal variables differ from active profile.",
            style="yellow",
        )
