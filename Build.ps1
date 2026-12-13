param(
    [string]$Zig = 'zig.exe',
    [string]$IncludePath = (Join-Path $PSScriptRoot 'headers'),
    [ValidateSet('x86', 'x64', 'arm64')]
    [string]$Architecture = 'x64'
)
$ErrorActionPreference = 'Stop'
$Architecture = $Architecture.ToLowerInvariant()
$target = @{x86='x86'; x64='x86_64'; arm64='aarch64'}[$Architecture] + '-windows-gnu'
$output = Join-Path $PSScriptRoot "dist/$Architecture"
New-Item -ItemType Directory -Path $output -Force | Out-Null
$baseUrl = 'https://raw.githubusercontent.com/notepad-plus-plus/notepad-plus-plus/v8.9.6.4/'
$headers = @{
    'PowerEditor/src/MISC/PluginsManager/PluginInterface.h'   = '33615003D321A654191D22D4E39A2188C9D42A3D837144F6F2039CC58CD7E1F4'
    'PowerEditor/src/MISC/PluginsManager/Notepad_plus_msgs.h' = '44302E98A6952254B4326B993929DF9A5F31F10D1545B46DD0C95510A20E7F20'
    'scintilla/include/Sci_Position.h'                        = '8B72E5C0B677ABAFC97D90588B05AE9ADFC568E6EE119F2E10967703EE230653'
    'scintilla/include/Scintilla.h'                           = 'BD71FF84F6A105D0C0022754B6E59A0660C596509E679ECC989C6E825A8CDA32'
}
New-Item -ItemType Directory -Path $IncludePath -Force | Out-Null
foreach ($entry in $headers.GetEnumerator()) {
    $file = Join-Path $IncludePath (Split-Path -Leaf $entry.Key)
    if (!(Test-Path -LiteralPath $file)) {
        Invoke-WebRequest -UseBasicParsing -Uri ($baseUrl + $entry.Key) -OutFile $file
    }
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $entry.Value) {
        throw "Unexpected Notepad++ header contents in $file"
    }
}
$dll = Join-Path $output 'NppBlankLines.dll'
$res = Join-Path $output 'NppBlankLines.res'
Write-Output "Building NppBlankLines for $target"
& $Zig rc /fo $res (Join-Path $PSScriptRoot 'NppBlankLines.rc')
if ($LASTEXITCODE -ne 0) { throw "Resource build failed with exit code $LASTEXITCODE" }
& $Zig c++ -std=c++17 -target $target -O2 -shared -fno-exceptions -fno-rtti -s -Wall -Wextra -I $IncludePath -o $dll (Join-Path $PSScriptRoot 'NppBlankLines.cpp') $res -luser32
if ($LASTEXITCODE -ne 0) { throw "Build failed with exit code $LASTEXITCODE" }

# Confirm the PE machine type and version before packaging a single root-level DLL.
$bytes = [IO.File]::ReadAllBytes($dll)
$pe = [BitConverter]::ToInt32($bytes, 60)
$machine = [BitConverter]::ToUInt16($bytes, $pe + 4)
if ($machine -ne @{x86=0x014c; x64=0x8664; arm64=0xaa64}[$Architecture]) {
    throw "Unexpected machine type $machine in $dll"
}
$version = (Get-Item -LiteralPath $dll).VersionInfo.FileVersionRaw
if (!$version -or $version.Major -lt 1) { throw 'Missing Windows file version' }
$zipPath = Join-Path $output "NppBlankLines.$Architecture.zip"
$stream = [IO.File]::Create($zipPath)
try {
    $zip = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Create)
    try {
        $entry = $zip.CreateEntry('NppBlankLines.dll')
        $entry.LastWriteTime = [DateTimeOffset]::new(2000, 1, 1, 0, 0, 0, [TimeSpan]::Zero)
        $file = $entry.Open()
        try { $file.Write($bytes, 0, $bytes.Length) } finally { $file.Dispose() }
    } finally { $zip.Dispose() }
} finally { $stream.Dispose() }
Write-Output "Packaged $zipPath ($version)"
Get-FileHash -LiteralPath $zipPath -Algorithm SHA256
