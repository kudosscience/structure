[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$ShortcutName = "Invoice Structurer",
    [string]$TargetBatPath,
    [string]$WorkingDirectory,
    [string]$IconPath
)

$projectRoot = Split-Path -Parent $PSScriptRoot

if (-not $TargetBatPath) {
    $TargetBatPath = Join-Path $projectRoot "launch_gui.bat"
}

if (-not $WorkingDirectory) {
    $WorkingDirectory = $projectRoot
}

if (-not (Test-Path $TargetBatPath)) {
    throw "Launcher not found at '$TargetBatPath'. Ensure launch_gui.bat exists."
}

$desktopPath = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktopPath ("{0}.lnk" -f $ShortcutName)

$wsh = New-Object -ComObject WScript.Shell
$shortcut = $wsh.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $TargetBatPath
$shortcut.WorkingDirectory = $WorkingDirectory
$shortcut.Description = "Start Invoice Structurer API and GUI"

if ($IconPath -and (Test-Path $IconPath)) {
    $shortcut.IconLocation = $IconPath
}

if ($PSCmdlet.ShouldProcess($shortcutPath, "Create or update desktop shortcut")) {
    $shortcut.Save()
    Write-Host "Shortcut created: $shortcutPath"
}
