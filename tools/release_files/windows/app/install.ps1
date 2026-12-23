# Wheel of the Year wallpaper - Windows installer (run via "Install.cmd").
# Registers a Task Scheduler task for the current user: daily at 00:01, catching up if the PC
# was off, plus at log-on. No administrator rights needed.
$ErrorActionPreference = 'Stop'

# The log is written as UTF-8 by Python and is full of Samhain ·, Mörsugur and Vegvísir. Without
# this the console renders them as "Samhain Â·", "MÃ¶rsugur", "VegvÃ­sir" - the install looks
# broken when it is only being read in the wrong alphabet.
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

# If anything below fails, say something a person can act on. rc1 stopped halfway and all it
# showed was a .NET InvalidCastException and a stack trace - true, and no use to anyone. The
# shortcuts are deliberately made BEFORE the wallpaper is drawn: if drawing fails because of a
# bad setting, you still need the Settings shortcut to go and fix it. So a part-finished install
# can leave real shortcuts standing, and the only honest thing is to say so and ask for another
# run, which rebuilds every one of them.
trap {
    Write-Host ''
    Write-Host '----------------------------------------------------------------'
    Write-Host 'The install did not finish.'
    Write-Host ''
    Write-Host 'Nothing has been damaged. Your pictures and your settings are untouched.'
    Write-Host 'Some shortcuts may be missing, and the wallpaper may not have been drawn.'
    Write-Host 'Running Install.cmd again is safe and finishes the job.'
    Write-Host ''
    Write-Host 'If it stops here again, please send this, with build\log.txt:'
    Write-Host "  $($_.Exception.Message)"
    Write-Host "  at line $($_.InvocationInfo.ScriptLineNumber) of install.ps1"
    Write-Host '----------------------------------------------------------------'
    exit 1
}
$App    = Split-Path -Parent $MyInvocation.MyCommand.Path
$Pyw    = Join-Path $App 'python\pythonw.exe'
$Script = Join-Path $App 'wheel-of-the-year.py'
$Name   = 'Wheel of the Year Wallpaper'
$Startup = Join-Path ([Environment]::GetFolderPath('Startup')) "$Name.lnk"

if (-not (Test-Path $Pyw)) { throw "Can't find $Pyw - please unzip the whole folder first." }

# Explorer will happily open a .zip and run things from inside it, unpacking to a folder under
# Temp that Windows deletes again on its own schedule. Everything then LOOKS right - the task
# registers, the shortcuts appear, the wallpaper is drawn and set - and days later the whole
# thing has silently evaporated, with a scheduled task pointing at nothing. Seen for real: the
# wallpaper was written to
#   ...\AppData\Local\Temp\<guid>_Wheel.of.the.Year.-.Windows.10-11.v1.4.0-rc3.zip.e74\...
# Refuse here, before a single thing is registered, because a half-life install that appears to
# work is worse than one that will not start.
$TempDir = [System.IO.Path]::GetTempPath().TrimEnd('\')
if ($App.ToLower().StartsWith($TempDir.ToLower()) -or $App -match '\.zip') {
    Write-Host ''
    Write-Host 'Please unzip the folder before installing.'
    Write-Host ''
    Write-Host 'This is running from inside the zip file, or from a temporary folder that'
    Write-Host 'Windows clears out on its own. Anything installed from here would look fine'
    Write-Host 'today and quietly stop working once that folder goes.'
    Write-Host ''
    Write-Host 'Right-click the .zip and choose "Extract All...", pick somewhere you will keep'
    Write-Host '(C:\Users\<you>\Pictures is ideal, and not inside OneDrive), then open the'
    Write-Host 'folder that comes out and double-click Install.cmd in there.'
    Write-Host ''
    Write-Host 'Nothing has been installed or changed.'
    Write-Host ''
    Write-Host "  it is running from: $App"
    exit 1
}

# First install: start from the default settings. Later updates keep the ones you have.
#
# It says which of the two it did, every time. Someone updated and lost their settings, and
# working out why afterwards meant guessing at what had been where - the zip carries no
# config.toml at all, so nothing in an update can overwrite one that is there, which leaves
# only "there wasn't one in this folder". Now the install tells you that while you can still
# see it, and names the folder it looked in.
$Root0 = Split-Path -Parent $App
$Settings0 = Join-Path $Root0 'config.toml'
$CarriedFrom = $null
if (Test-Path $Settings0) {
    $KeptSettings = $true
} else {
    $KeptSettings = $false

    # No settings here - but this may still be an update that landed in a new folder rather
    # than a first install. It usually is: the download is named after its version, so when
    # Windows offers to extract it, the folder it suggests is named after that zip, and the new
    # copy appears BESIDE the old one instead of merging with it. Following the README to the
    # letter still produces two installs and a fresh settings file.
    #
    # The scheduled task from the previous install is still registered at this point, and its
    # action says exactly which folder that install is in. So ask it, and bring the settings
    # across. Losing them is the surprise; keeping them is what an update is for. The old
    # folder is left completely untouched.
    try {
        $prev = Get-ScheduledTask -TaskName $Name -ErrorAction SilentlyContinue
        if ($prev -and $prev.Actions -and $prev.Actions[0].Arguments) {
            $prevScript = $prev.Actions[0].Arguments.Trim('"', ' ')
            if ($prevScript) {
                $prevRoot = Split-Path -Parent (Split-Path -Parent $prevScript)
                $prevCfg  = Join-Path $prevRoot 'config.toml'
                if ($prevRoot -and ($prevRoot -ne $Root0) -and (Test-Path $prevCfg)) {
                    Copy-Item $prevCfg $Settings0 -Force
                    $KeptSettings = $true
                    $CarriedFrom = $prevRoot
                }
            }
        }
    } catch { }   # any trouble asking: fall through to the defaults, never fail the install

    if (-not $KeptSettings) {
        Copy-Item (Join-Path $Root0 'config.default.toml') $Settings0
    }
}

$action   = New-ScheduledTaskAction -Execute $Pyw -Argument "`"$Script`"" -WorkingDirectory $App
$daily    = New-ScheduledTaskTrigger -Daily -At '00:01'
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
            -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
$desc     = 'Redraws the Wheel of the Year desktop wallpaper each day.'

try {
    $logon = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
    Register-ScheduledTask -TaskName $Name -Action $action -Trigger @($daily, $logon) `
        -Settings $settings -Description $desc -Force | Out-Null
    if (Test-Path $Startup) { Remove-Item $Startup }
} catch {
    # Some Windows setups only allow log-on tasks for administrators: use the Startup folder instead.
    Register-ScheduledTask -TaskName $Name -Action $action -Trigger $daily `
        -Settings $settings -Description $desc -Force | Out-Null
    $ws  = New-Object -ComObject WScript.Shell
    $lnk = $ws.CreateShortcut($Startup)
    $lnk.TargetPath = $Pyw; $lnk.Arguments = "`"$Script`""; $lnk.WorkingDirectory = $App
    $lnk.Save()
}

# The Settings shortcut opens the Settings window. If PyQt6 ever fails to load, settings.py
# opens config.toml in the default text editor instead, so this shortcut always does something.
$Root = Split-Path -Parent $App
$ws   = New-Object -ComObject WScript.Shell
$set  = $ws.CreateShortcut((Join-Path $Root 'Settings.lnk'))
$set.TargetPath       = $Pyw
$set.Arguments        = "`"$(Join-Path $App 'settings.py')`""
$set.WorkingDirectory = $App
$set.IconLocation     = Join-Path $App 'assets\icons\settings.ico'
$set.Description      = 'Change how the Wheel of the Year wallpaper looks'
$set.Save()

# One folder on the desktop holding everything, so it is all in the same place.
$Folder = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Wheel of the Year'
New-Item -ItemType Directory -Path $Folder -Force | Out-Null

$d = $ws.CreateShortcut((Join-Path $Folder 'Settings.lnk'))
$d.TargetPath = $set.TargetPath; $d.Arguments = $set.Arguments
$d.WorkingDirectory = $App; $d.IconLocation = $set.IconLocation
$d.Description = $set.Description
$d.Save()

# The app itself: Today, Pictures and Settings in one window, with a moon in the system tray.
# Earlier versions had no window on Windows at all, because PyQt6 was not bundled; it is now.
# pythonw.exe, not python.exe, so no black console window sits behind it.
#
# $win, not $app: PowerShell variable names are case-insensitive, so $app and $App are one
# variable. Calling it $app overwrote $App - the install folder - with a COM object, and the
# install died three lines later. tools/test_windows_scripts.py now refuses that outright.
$win = $ws.CreateShortcut((Join-Path $Folder 'Wheel of the Year.lnk'))
$win.TargetPath       = $Pyw
$win.Arguments        = "`"$(Join-Path $App 'app.py')`""
$win.WorkingDirectory = $App
$win.IconLocation     = Join-Path $App 'assets\icons\moon.ico'
$win.Description      = "Today's wallpaper, your pictures and every setting, in one window"
$win.Save()

# And in the Start menu, so it can be found by typing its name - the Windows equivalent of the
# menu entry the Linux installer writes.
$Programs = Join-Path ([Environment]::GetFolderPath('Programs')) 'Wheel of the Year'
New-Item -ItemType Directory -Path $Programs -Force | Out-Null
$m = $ws.CreateShortcut((Join-Path $Programs 'Wheel of the Year.lnk'))
$m.TargetPath = $win.TargetPath; $m.Arguments = $win.Arguments
$m.WorkingDirectory = $App; $m.IconLocation = $win.IconLocation
$m.Description = $win.Description
$m.Save()

$upd = $ws.CreateShortcut((Join-Path $Folder 'Update Wallpaper Now.lnk'))
$upd.TargetPath       = Join-Path $Root 'Update Wallpaper Now.cmd'
$upd.WorkingDirectory = $Root
$upd.IconLocation     = Join-Path $App 'assets\icons\update.ico'
$upd.Description      = "Redraw today's wallpaper with your latest pictures and settings"
$upd.Save()

# All four picture folders, not just the backgrounds. A single "Pictures" shortcut pointing at
# backgrounds hid the other three - the wedges, the ring symbols and the centre - with nothing
# leading to them. The ring symbols matter more than they look: with festival_only they are what
# lights between one Sabbat and the next.
$Pics = Join-Path $Folder 'Pictures'
New-Item -ItemType Directory -Path $Pics -Force | Out-Null
Remove-Item (Join-Path $Folder 'Pictures.lnk') -ErrorAction SilentlyContinue   # older versions
Remove-Item (Join-Path $Pics 'Ring symbols.lnk') -ErrorAction SilentlyContinue # called that briefly

foreach ($pair in @(@('Backgrounds','backgrounds'), @('Wedges','wedges'),
                    @('Sabbat ring','sabbat-ring'), @('Centre','center'))) {
    $link = $ws.CreateShortcut((Join-Path $Pics ($pair[0] + '.lnk')))
    $link.TargetPath = Join-Path $Root $pair[1]
    $link.Save()
}

# Straight to the install folder too: the README, the CHANGELOG, install.ps1 and build\log.txt
# (the file to send if something goes wrong) all live there, and it is easily lost track of.
$prog = $ws.CreateShortcut((Join-Path $Folder 'Program folder.lnk'))
$prog.TargetPath  = $Root
$prog.Description = 'The install itself: README, log, Install and Uninstall'
$prog.Save()

# tidy away loose icons older versions left on the desktop
foreach ($old in @('Wheel of the Year Settings.lnk', 'Wheel of the Year Update Now.lnk')) {
    $f = Join-Path ([Environment]::GetFolderPath('Desktop')) $old
    if (Test-Path $f) { Remove-Item $f }
}

# Count the log before drawing, so what we print afterwards is this install's own lines and
# not last night's. A normal run writes two: the picture it drew, and "wallpaper set". Asking
# for the last three therefore showed a line from a previous day on every upgrade.
$log = Join-Path (Split-Path -Parent $App) 'build\log.txt'
$was = 0
if (Test-Path $log) { $was = @(Get-Content $log -Encoding UTF8).Count }

Write-Host 'Drawing today''s wallpaper...'
Start-Process -FilePath $Pyw -ArgumentList "`"$Script`"" -WorkingDirectory $App -Wait
if (Test-Path $log) { Get-Content $log -Encoding UTF8 | Select-Object -Skip $was }
Write-Host ''
Write-Host 'Wheel of the Year @VERSION@'
Write-Host 'Installed. The wallpaper now refreshes every night at 00:01 and when you log in.'
if ($CarriedFrom) {
    Write-Host 'This is an update that landed in a new folder, so your settings were brought'
    Write-Host 'across from the copy you already had:'
    Write-Host "  $CarriedFrom"
    Write-Host 'That folder is untouched. YOUR PICTURES ARE STILL IN IT - move them over, or'
    Write-Host 'they will not be used. Once they are, the old folder can be deleted.'
} elseif ($KeptSettings) {
    Write-Host 'Your existing settings were kept.'
} else {
    Write-Host 'No settings file was here, so this started from the defaults. If you meant to'
    Write-Host 'update an install you already had, it was somewhere else - your old settings'
    Write-Host 'are still in that folder, in config.toml, and can be copied over this one.'
}
Write-Host "  settings file: $Settings0" 
Write-Host 'If you move this folder, run Install again.'
Write-Host 'On your desktop there is now a "Wheel of the Year" folder holding Wheel of the'
Write-Host 'Year (the app itself), Settings, Update Wallpaper Now, Pictures (Backgrounds,'
Write-Host 'Wedges, Sabbat ring, Centre) and Program folder (the install itself - README,'
Write-Host 'log, Install and Uninstall).'
# A new picture is drawn every single day into build\wallpaper. Inside a folder OneDrive backs
# up - which on Windows 11 often includes the Desktop, where people naturally put this - every
# one of those gets uploaded. README.txt says to install elsewhere, but by the time anyone reads
# the install output the folder is already wherever it is, so say it here where it matters.
# It is a note, not a refusal: it is their computer and their storage.
$sync = @($env:OneDrive, $env:OneDriveConsumer, $env:OneDriveCommercial) |
        Where-Object { $_ -and $Root.ToLower().StartsWith($_.ToLower()) }
if ($sync) {
    Write-Host ''
    Write-Host 'Worth knowing: this folder is inside OneDrive.'
    Write-Host 'A new wallpaper picture is drawn every day, and OneDrive will upload each one.'
    Write-Host 'Nothing is wrong, and it will work - but if you would rather it did not use your'
    Write-Host 'storage that way, move the whole folder somewhere outside OneDrive and run'
    Write-Host 'Install.cmd again. Your pictures and settings move with it.'
}

Write-Host ''
Write-Host 'New in this version: "Wheel of the Year" in that folder opens an app window -'
Write-Host 'today''s wallpaper and why it chose what it did, every picture folder and how full'
Write-Host 'it is, and all the settings with dropdowns and colour pickers instead of typing.'
Write-Host 'Closing the window leaves a moon in the system tray; quit from there to close it.'
Write-Host 'Settings and Update Wallpaper Now still work on their own, as before.'
