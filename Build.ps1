param(
    [string]$Zig = 'zig.exe',
    [string]$IncludePath = (Join-Path $PSScriptRoot 'headers')
)
$ErrorActionPreference = 'Stop'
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
$dll = Join-Path $PSScriptRoot 'NppBlankLines.dll'
$res = Join-Path $PSScriptRoot 'NppBlankLines.res'
& $Zig rc /fo $res (Join-Path $PSScriptRoot 'NppBlankLines.rc')
if ($LASTEXITCODE -ne 0) { throw "Resource build failed with exit code $LASTEXITCODE" }
& $Zig c++ -std=c++17 -target x86_64-windows-gnu -O2 -shared -fno-exceptions -fno-rtti -s -Wall -Wextra -I $IncludePath -o $dll (Join-Path $PSScriptRoot 'NppBlankLines.cpp') $res -luser32
if ($LASTEXITCODE -ne 0) { throw "Build failed with exit code $LASTEXITCODE" }
Get-FileHash -LiteralPath $dll -Algorithm SHA256
