# cccfg

`cccfg` lets you switch Claude Code API configurations in one command.

It is designed for Windows PowerShell workflows and keeps your configurations in a single local file.

## Features

- Manage multiple named API configurations.
- Switch the active configuration quickly.
- Validate current shell env vars against the active configuration.
- Works as Python package or standalone `cccfg.exe`.

## Install

### Windows

Following command will register the wrapper of cccfg for your Windows PC, and automatically package the whole project to `cccfg.exe`

```powershell
cd Path\to\cccfg
.\scripts\build_exe.ps1
```

Build behavior:

- If `claude.exe` is found on PATH, output `cccfg.exe` to the same directory.
- If not found, fall back to `$HOME\.local\bin`.

You can force output directory:

```powershell
.\scripts\build_exe.ps1 -OutputDir "C:\Users\<your-user>\.local\bin"
```

If needed, add `$HOME\.local\bin` to user PATH:

```powershell
$binPath = "$HOME\.local\bin"
[Environment]::SetEnvironmentVariable("Path", $env:Path + ";" + $binPath, "User")
```

Open a new terminal and verify:

```powershell
cccfg --help
```

## First-Time Setup

Run once:

```powershell
cccfg init
```

Then either restart terminal, or apply now:

```powershell
. $PROFILE.CurrentUserAllHosts
```

`init` installs shell integration into user-level `profile.ps1` files for Windows PowerShell and PowerShell 7.

## Commands

- `cccfg init`
- `cccfg list`
- `cccfg add [name] [--key ... --url ... --model ...] [--from ...]`
- `cccfg use <name>`
- `cccfg status`
- `cccfg remove <name>`

## Typical Workflow

```powershell
cccfg init
. $PROFILE.CurrentUserAllHosts

cccfg add work --key sk-xxx --url https://api.anthropic.com --model claude-opus-4-6
cccfg use work
cccfg status
cccfg list
```

## Configuration File

Stored at:

`C:\Users\<your-user>\.cccfg.json`

Format:

```json
{
  "profiles": {
    "work": {
      "key": "sk-xxx",
      "url": "https://api.anthropic.com",
      "model": "claude-opus-4-6"
    }
  },
  "active": "work"
}
```

## Important Notes

- `cccfg use` needs shell integration to update env vars in the current PowerShell session.
- Without shell integration, `use` still updates active configuration in the config file, but cannot mutate parent-shell env vars directly.

## Roadmap

### Planned

- Add a `doctor` command for environment diagnosis and quick fixes.
- Add `import` and `export` commands for easy backup/migration.
- Add support for `cmd.exe` usage (batch wrapper and profile-less flow).
- Add cross-platform support for macOS and Linux shells.
- Add shell completion generation for PowerShell, Bash, and Zsh.
- Add compatibility with Claude native API switching workflows.
- Add optional secure key storage integration (Windows Credential Manager / Keychain / Secret Service).

### Additional Improvements

- Add automatic update checks for the standalone binary.
- Add a full integration test matrix across shells and operating systems.
- Rewrite core logic in Rust for performance and distribution simplicity.
- Contributions, suggestions, and feedback are always welcome.