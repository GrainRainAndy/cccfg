"""Logic for printing PowerShell scripts & reading env vars."""

import os


def generate_use_script(name: str, key: str, url: str, model: str) -> str:
    """Generate PowerShell commands to switch environment variables.

    The output is executed by the PowerShell wrapper via Invoke-Expression.
    """
    lines = [
        f'$env:ANTHROPIC_API_KEY="{key}"',
        f'$env:ANTHROPIC_BASE_URL="{url}"',
        f'$env:ANTHROPIC_MODEL="{model}"',
        f'Write-Host "Switched to: {name}"',
        f'Write-Host "Model in use: {model}"',
        'Write-Host "Environment variables updated for the current session."',
    ]
    return "\n".join(lines)


POWERSHELL_WRAPPER = r"""
function cccfg {
    param(
        [Parameter(Position=0, ValueFromRemainingArguments=$true)]
        [string[]]$Arguments
    )

    $exeCommand = Get-Command cccfg.exe -ErrorAction SilentlyContinue
    if ($exeCommand) {
        $rawResult = & $exeCommand.Source @Arguments
    } else {
        $rawResult = & python -m cccfg.cli @Arguments
    }

    # Execute only environment/script lines; print regular text as-is.
    foreach ($line in @($rawResult)) {
        if ($line.Trim() -ne '') {
            if ($line -match "^\`$env:" -or $line -match "^Write-Host") {
                Invoke-Expression $line
            } else {
                Write-Host $line
            }
        }
    }

    # If init was just run, reload CurrentUserAllHosts profile in this session.
    if ($Arguments.Count -gt 0 -and $Arguments[0] -eq "init") {
        $allHosts = $PROFILE.CurrentUserAllHosts
        if ($allHosts -and (Test-Path $allHosts)) {
            . $allHosts
            Write-Host "PowerShell profile reloaded." 
        }
    }
}
""".strip()


def get_wrapper_script() -> str:
    """Return the PowerShell wrapper function template."""
    return POWERSHELL_WRAPPER


def find_profile_paths() -> list[str]:
    """Return candidate PowerShell profile paths in preferred order."""
    # Use CurrentUserAllHosts only (conda-like) for both PowerShell 7 and Windows PowerShell.
    home = os.path.expanduser("~")
    ps7_allhosts = os.path.join(home, "Documents", "PowerShell", "profile.ps1")
    winps_allhosts = os.path.join(home, "Documents", "WindowsPowerShell", "profile.ps1")

    preferred_family = None

    # Prefer paths from the current shell family inferred from PSModulePath.
    psmodule_path = os.environ.get("PSModulePath", "")
    parts = [p.lower() for p in psmodule_path.split(os.pathsep) if p]
    if parts:
        first = parts[0]
        if "windowspowershell" in first:
            preferred_family = "winps"
        elif "\\powershell\\" in first or first.endswith("\\powershell"):
            preferred_family = "ps7"

    if preferred_family == "winps":
        candidates = [winps_allhosts, ps7_allhosts]
    elif preferred_family == "ps7":
        candidates = [ps7_allhosts, winps_allhosts]
    else:
        candidates = [winps_allhosts, ps7_allhosts]

    ordered: list[str] = []
    for path in candidates:
        if path not in ordered:
            ordered.append(path)
    return ordered


def find_profile_path() -> str | None:
    """Find the primary PowerShell $PROFILE file path on Windows."""
    paths = find_profile_paths()

    # Fallback to whichever profile already exists.
    for path in paths:
        if os.path.exists(path):
            return path

    # Default to PowerShell 7 profile location when none exists yet.
    return paths[0]


def _extract_wrapper_function(content: str) -> str | None:
    """Extract the cccfg function block from profile content."""
    start = content.find("function cccfg {")
    if start == -1:
        return None
    # Find the matching closing brace
    depth = 0
    for i in range(start, len(content)):
        if content[i] == '{':
            depth += 1
        elif content[i] == '}':
            depth -= 1
            if depth == 0:
                return content[start:i+1]
    return None


def install_wrapper(profile_path: str) -> bool:
    """Install or update the PowerShell wrapper in the user's $PROFILE file.

    Returns True if wrapper was newly installed or updated.
    """
    wrapper = get_wrapper_script()

    write_mode = "a"

    if os.path.exists(profile_path):
        with open(profile_path, "r", encoding="utf-8") as f:
            content = f.read()

        existing_wrapper = _extract_wrapper_function(content)
        wrapper_exists = existing_wrapper is not None

        # Replace existing wrapper if it differs from the new one
        if wrapper_exists and existing_wrapper != wrapper:
            # Remove old wrapper function and any cccfg comment block
            start = content.find("# cccfg")
            if start == -1:
                start = content.find("function cccfg {")
            if start == -1:
                return False
            end = content.find("}", start)
            # Find the actual end of the function (last closing brace)
            depth = 0
            for i in range(start, len(content)):
                if content[i] == '{':
                    depth += 1
                elif content[i] == '}':
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
            new_content = content[:start].rstrip()
            new_content += "\n\n" + wrapper + "\n"
            with open(profile_path, "w", encoding="utf-8") as f:
                f.write(new_content)
            return True

        if wrapper_exists:
            return False

        new_content = content.rstrip("\n")
        new_content += "\n\n" + wrapper + "\n"
        write_mode = "w"
    else:
        os.makedirs(os.path.dirname(profile_path), exist_ok=True)
        new_content = wrapper + "\n"
        write_mode = "w"

    with open(profile_path, write_mode, encoding="utf-8") as f:
        f.write(new_content)
    return True
