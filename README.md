# Blank Lines for Notepad++

This simple plugin opens new tabs with 30 blank lines by default. I've never liked starting with just one line, so I always end up holding down Enter to give myself some room. This plugin does that for me. You can change the line count in Settings.

[Download Blank Lines for Windows x64](https://github.com/tedparkes/NppBlankLines/releases/latest/download/NppBlankLines.x64.zip)

## Choose your starting space

1. Go to **Plugins → Blank Lines → Settings**.
2. Enter the total number of lines you want, from **1 to 10,000**, and choose **OK**.
3. Press **Ctrl+N**. The cursor starts at the top, and you can click straight into any of the blank lines.

Your choice carries over after a restart. To turn the plugin off without losing your preferred count, uncheck **Plugins → Blank Lines → Enable for new tabs**. To skip the extra lines just once, press **Ctrl+Z** immediately after creating a tab.

The plugin leaves open tabs, restored notes, and existing files alone. A new tab starts out unmodified. The line breaks are real, so unused ones will be included if you save the file. For example, 30 lines means 29 line breaks in your default line-ending format.

## Install

Use the x64 edition of Notepad++ 8.9.6.4 or later. Check **? → Debug Info** for your version and architecture.

1. Download the ZIP above and extract **NppBlankLines.dll**.
2. In Notepad++, choose **Plugins → Open Plugins Folder**. Create a folder there named **NppBlankLines**.
3. Save your work and close Notepad++. Copy the DLL into that folder and reopen Notepad++.

The final path under your Notepad++ installation should be `plugins\NppBlankLines\NppBlankLines.dll`. To uninstall, close Notepad++ and remove that DLL.

## Build from source

With PowerShell 7 and [Zig 0.15.2](https://ziglang.org/download/) on Windows, run the following in the repository folder.

```powershell
./Build.ps1 -Zig 'C:\path\to\zig.exe'
```

The script downloads four [Notepad++ 8.9.6.4 headers](https://github.com/notepad-plus-plus/notepad-plus-plus/tree/v8.9.6.4), verifies their SHA-256 checksums, and builds the x64 DLL. The plugin runs without a scripting engine.

## License

[GNU GPL v3 or later](LICENSE)
