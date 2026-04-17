# cccfg - Claude Code Configuration Guard
# PowerShell interceptor function
# This function intercepts cccfg commands and delegates to the Python core,
# then executes any PowerShell output from Python via Invoke-Expression.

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
