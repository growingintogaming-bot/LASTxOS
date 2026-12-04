$ErrorActionPreference = "SilentlyContinue"
$computer = Get-CimInstance Win32_ComputerSystem
$bios = Get-CimInstance Win32_BIOS
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$os = Get-CimInstance Win32_OperatingSystem
$gpu = Get-CimInstance Win32_VideoController | Select-Object Name, AdapterRAM
$disk = Get-CimInstance Win32_DiskDrive | Select-Object Model, Size, InterfaceType
$network = Get-CimInstance Win32_NetworkAdapter | Where-Object { $_.PhysicalAdapter } | Select-Object Name, AdapterType
$firmware = if ($env:firmware_type) { $env:firmware_type } else { "Unknown" }
$secureBoot = try { Confirm-SecureBootUEFI } catch { "Unavailable" }

$report = @(
    "LASTxOS hardware report"
    "Generated: $(Get-Date -Format s)"
    ""
    "Manufacturer: $($computer.Manufacturer)"
    "Model: $($computer.Model)"
    "System type: $($computer.SystemType)"
    "Memory: $([math]::Round($computer.TotalPhysicalMemory / 1GB, 1)) GB"
    "Processor: $($cpu.Name)"
    "Windows architecture: $($os.OSArchitecture)"
    "Firmware mode: $firmware"
    "Secure Boot: $secureBoot"
    "BIOS: $($bios.SMBIOSBIOSVersion)"
    ""
    "Graphics:"
    ($gpu | Format-Table -AutoSize | Out-String).TrimEnd()
    ""
    "Storage:"
    ($disk | Format-Table -AutoSize | Out-String).TrimEnd()
    ""
    "Network adapters:"
    ($network | Format-Table -AutoSize | Out-String).TrimEnd()
)

$output = Join-Path (Get-Location) "LASTxOS-hardware.txt"
$report | Set-Content -Path $output -Encoding UTF8
Write-Host "Hardware report created at $output"
