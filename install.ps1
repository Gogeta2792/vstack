[CmdletBinding()]
param(
    [Alias('Target')][string]$TargetDir = (Join-Path $HOME '.claude/skills'),
    [switch]$Uninstall
)
$ErrorActionPreference = 'Stop'
$arguments = @((Join-Path $PSScriptRoot 'tools/install_skills.py'), '--target', $TargetDir)
if ($Uninstall) { $arguments += '--uninstall' }
& python @arguments
exit $LASTEXITCODE
