# Blank Lines for Notepad++

This simple plugin opens new tabs with 30 blank lines by default. I've never liked starting with just one line, so I always end up holding down Enter to give myself some room. This plugin does that for me. You can change the line count in Settings.

[![Build and test](https://github.com/tedparkes/NppBlankLines/actions/workflows/build.yml/badge.svg)](https://github.com/tedparkes/NppBlankLines/actions/workflows/build.yml)

## Download

Open **? → Debug Info** in Notepad++ and match the edition shown there. For example, if you run 32-bit Notepad++ on 64-bit Windows, choose x86. All builds require Notepad++ 8.9.6.4 or later.

| Notepad++ edition | Windows download |
| --- | --- |
| 64-bit (x64) | [NppBlankLines.x64.zip](https://github.com/tedparkes/NppBlankLines/releases/latest/download/NppBlankLines.x64.zip) |
| 32-bit (x86 / Win32) | [NppBlankLines.x86.zip](https://github.com/tedparkes/NppBlankLines/releases/latest/download/NppBlankLines.x86.zip) |
| ARM64 | [NppBlankLines.arm64.zip](https://github.com/tedparkes/NppBlankLines/releases/latest/download/NppBlankLines.arm64.zip) |

## Choose your starting space

1. Go to **Plugins → Blank Lines → Settings**.
2. Enter the total number of lines you want, from **1 to 10,000**, and choose **OK**.
3. Press **Ctrl+N**. The cursor starts at the top, and you can click straight into any of the blank lines.

Your choice carries over after a restart. To turn the plugin off without losing your preferred count, uncheck **Plugins → Blank Lines → Enable for new tabs**. To skip the extra lines just once, press **Ctrl+Z** immediately after creating a tab.

The plugin leaves open tabs, restored notes, and existing files alone. A new tab starts out unmodified. The line breaks are real, so unused ones will be included if you save the file. For example, 30 lines means 29 line breaks in your default line-ending format.

## Install

If **Blank Lines** appears in **Plugins → Plugins Admin**, select it and click **Install**. For a manual installation, follow these steps.

1. Download the matching ZIP above and extract **NppBlankLines.dll**.
2. In Notepad++, choose **Plugins → Open Plugins Folder**. Create a folder there named **NppBlankLines**.
3. Save your work and close Notepad++. Copy the DLL into that folder and reopen Notepad++.

The final path under your Notepad++ installation should be `plugins\NppBlankLines\NppBlankLines.dll`. To uninstall, close Notepad++ and remove that DLL.

## Build and test

With PowerShell 7 and [Zig 0.15.2](https://ziglang.org/download/) on Windows, run the following in the repository folder.

```powershell
./Build.ps1 -Architecture x64 -Zig 'C:\path\to\zig.exe'
```

Choose `x86`, `x64` (the default), or `arm64`. The script verifies the SHA-256 checksums of four [Notepad++ headers](https://github.com/notepad-plus-plus/notepad-plus-plus/tree/v8.9.6.4), builds the DLL, and checks its architecture and file version. The DLL and the Plugins Admin ZIP are in `dist/<architecture>/`.

On a Windows host that can run the selected edition, use Python 3.11 or later to test the ZIP.

```powershell
python -B tests/portable.py x64 dist/x64/NppBlankLines.x64.zip
```

The test downloads and verifies portable Notepad++ 8.9.6.4 and 8.9.9.1. It uses a temporary directory for each version and checks new tabs, typing, undo, settings after restart, and existing files. GitHub Actions runs these tests on all three editions, including native Windows on ARM. The plugin itself needs neither Python nor Zig.

## License

[GNU GPL v3 or later](LICENSE)
