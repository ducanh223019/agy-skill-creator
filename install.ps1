<#
.SYNOPSIS
    Install the Antigravity Skill Creator plugin or .skill archive on Windows.

.DESCRIPTION
    Supports installing:
      - plugin          -> %USERPROFILE%\.gemini\config\plugins\skill-creator\
      - global-skill    -> %USERPROFILE%\.gemini\config\skills\skill-creator\
      - workspace-skill -> <WorkspacePath>\.agents\skills\skill-creator\

    Refuses to overwrite an existing destination unless -Force is specified.
    -FromArchive is only supported with -Target global-skill or workspace-skill.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target plugin
    powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target plugin -Force
    powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target global-skill -FromArchive .\dist\skill-creator.skill
    powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target workspace-skill -WorkspacePath "D:\MyProject"
#>
[CmdletBinding()]
param(
    [ValidateSet("plugin", "global-skill", "workspace-skill")]
    [string]$Target = "plugin",

    [string]$WorkspacePath = "",

    [string]$FromArchive = "",

    [string]$HomeOverride = "",

    [switch]$Force
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$HomeDir = if ($HomeOverride) { $HomeOverride } else { $env:USERPROFILE }

function Fail-Install {
    param([string]$Message)
    [Console]::Error.WriteLine("Error: $Message")
    exit 1
}

function Copy-FilteredTree {
    param([string]$Source, [string]$Destination)
    $excludeNames = @(
        ".git", "__pycache__", "tests", "dist", "docs",
        ".gitignore", ".gitattributes", ".pytest_cache", "node_modules", ".context-pilot",
        ".github", ".claude-plugin", ".codex-plugin",
        "README.vi.md", "NOTICE", "CONTRIBUTING.md", "SECURITY.md", "install.sh"
    )
    $excludeFiles = @("social-preview.png")
    New-Item -ItemType Directory -Force -Path $Destination | Out-Null
    $srcResolved = (Resolve-Path $Source).Path.TrimEnd('\')
    Get-ChildItem -Path $srcResolved -Recurse -Force | ForEach-Object {
        $rel = $_.FullName.Substring($srcResolved.Length).TrimStart('\')
        $parts = $rel -split '\\'
        foreach ($p in $parts) {
            if ($excludeNames -contains $p -or $p.EndsWith("-workspace")) { return }
        }
        if ($excludeFiles -contains $_.Name) { return }
        if ($_.Name -like "*.pyc" -or $_.Name -like "*.pyo" -or $_.Name -like "*.skill") { return }
        $destPath = Join-Path $Destination $rel
        if ($_.PSIsContainer) {
            New-Item -ItemType Directory -Force -Path $destPath | Out-Null
        } else {
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destPath) | Out-Null
            Copy-Item -Path $_.FullName -Destination $destPath -Force
        }
    }
}

if ($Target -eq "plugin") {
    if ($FromArchive) {
        Fail-Install "-FromArchive cannot be used with -Target plugin. Use -Target global-skill or -Target workspace-skill."
    }
    $dest = Join-Path $HomeDir ".gemini\config\plugins\skill-creator"
    if (Test-Path $dest) {
        if (-not $Force) {
            Fail-Install "Destination already exists: $dest. Re-run with -Force to overwrite."
        }
        Remove-Item -Recurse -Force $dest
    }
    Copy-FilteredTree -Source $RepoRoot -Destination $dest
    Write-Host "Installed Antigravity plugin -> $dest"

    $pluginJson = Join-Path $dest "plugin.json"
    if (-not (Test-Path $pluginJson)) {
        Fail-Install "Verification failed: missing $pluginJson"
    }
    try {
        $manifest = Get-Content -Raw -Encoding UTF8 $pluginJson | ConvertFrom-Json
    } catch {
        Fail-Install "Verification failed: invalid JSON in $pluginJson ($($_.Exception.Message))"
    }
    if (-not $manifest.name -or -not $manifest.version) {
        Fail-Install "Verification failed: plugin.json must define non-empty 'name' and 'version'"
    }

    $skillMd = Join-Path $dest "skills\skill-creator\SKILL.md"
    if (-not (Test-Path $skillMd)) {
        Fail-Install "Verification failed: missing $skillMd"
    }
    Write-Host "Verified plugin '$($manifest.name)' v$($manifest.version) -> $skillMd"
    exit 0
}

if ($Target -eq "global-skill") {
    $skillsRoot = Join-Path $HomeDir ".gemini\config\skills"
} else {
    if (-not $WorkspacePath) {
        Fail-Install "-WorkspacePath is required when -Target workspace-skill"
    }
    $skillsRoot = Join-Path $WorkspacePath ".agents\skills"
}

if ($FromArchive -and -not (Test-Path $FromArchive)) {
    Fail-Install "Archive not found: $FromArchive"
}

$skillDest = Join-Path $skillsRoot "skill-creator"
if (Test-Path $skillDest) {
    if (-not $Force) {
        Fail-Install "Destination already exists: $skillDest. Re-run with -Force to overwrite."
    }
    Remove-Item -Recurse -Force $skillDest
}

New-Item -ItemType Directory -Force -Path $skillsRoot | Out-Null

if ($FromArchive) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::ExtractToDirectory((Resolve-Path $FromArchive).Path, $skillsRoot)
    Write-Host "Unpacked $FromArchive -> $skillDest"
} else {
    $srcSkill = Join-Path $RepoRoot "skills\skill-creator"
    Copy-FilteredTree -Source $srcSkill -Destination $skillDest
    Write-Host "Installed skill -> $skillDest"
}

$verifyMd = Join-Path $skillDest "SKILL.md"
if (-not (Test-Path $verifyMd)) {
    Fail-Install "Verification failed: missing $verifyMd"
}
Write-Host "Verified: $verifyMd"
