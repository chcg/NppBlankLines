// SPDX-License-Identifier: GPL-3.0-or-later
// Build against the official Notepad++ and Scintilla plugin headers.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <algorithm>
#include <vector>
#include "PluginInterface.h"
#include "resource.h"

extern "C" IMAGE_DOS_HEADER __ImageBase;

namespace {
constexpr int defaultLines = 30;
constexpr int maxLines = 10000;
int lines = defaultLines;
constexpr wchar_t name[] = L"Blank Lines";
NppData host;
bool ready = false;
bool enabled = true;
wchar_t settings[MAX_PATH]{};
std::vector<UINT_PTR> excluded;

void toggle();
void configure();
FuncItem commands[] = {
    {L"Enable for new tabs", toggle, 0, true, nullptr},
    {L"Settings...", configure, 0, false, nullptr}
};

LRESULT npp(UINT msg, WPARAM w = 0, LPARAM l = 0) {
    return SendMessageW(host._nppHandle, msg, w, l);
}

void loadSettings() {
    constexpr wchar_t suffix[] = L"\\NppBlankLines.ini";
    const auto n = npp(NPPM_GETPLUGINSCONFIGDIR);
    if (n > 0 && n <= static_cast<LRESULT>(_countof(settings) - _countof(suffix))
        && npp(NPPM_GETPLUGINSCONFIGDIR, n + 1, reinterpret_cast<LPARAM>(settings))) {
        lstrcatW(settings, suffix);
        enabled = GetPrivateProfileIntW(L"NewTabs", L"Enabled", 1, settings) != 0;
        const UINT saved = GetPrivateProfileIntW(L"NewTabs", L"Lines", defaultLines, settings);
        if (saved >= 1 && saved <= maxLines) lines = static_cast<int>(saved);
    }
    npp(NPPM_SETMENUITEMCHECK, commands[0]._cmdID, enabled);
}

void saveSetting(const wchar_t* key, const wchar_t* value) {
    if (!*settings || !WritePrivateProfileStringW(L"NewTabs", key, value, settings)) {
        MessageBoxW(host._nppHandle, L"This change applies only until Notepad++ closes. "
                    L"The setting could not be saved.", name, MB_ICONWARNING);
    }
}

void toggle() {
    enabled = !enabled;
    npp(NPPM_SETMENUITEMCHECK, commands[0]._cmdID, enabled);
    saveSetting(L"Enabled", enabled ? L"1" : L"0");
}

INT_PTR CALLBACK settingsProc(HWND dlg, UINT msg, WPARAM w, LPARAM) {
    if (msg == WM_INITDIALOG) {
        SetDlgItemInt(dlg, IDC_LINES, lines, FALSE);
        npp(NPPM_DARKMODESUBCLASSANDTHEME, NppDarkMode::dmfInit, reinterpret_cast<LPARAM>(dlg));
        return TRUE;
    }
    if (msg == WM_CLOSE || (msg == WM_COMMAND && LOWORD(w) == IDCANCEL)) {
        EndDialog(dlg, IDCANCEL);
        return TRUE;
    }
    if (msg != WM_COMMAND || LOWORD(w) != IDOK) return FALSE;
    wchar_t input[16]{};
    const int count = GetDlgItemTextW(dlg, IDC_LINES, input, _countof(input));
    const int value = count > 0 && count <= 5 && wcsspn(input, L"0123456789") == size_t(count)
        ? _wtoi(input) : 0;
    if (value < 1 || value > maxLines) {
        SetDlgItemTextW(dlg, IDC_HINT, L"Enter a whole number from 1 to 10,000.");
        SetFocus(GetDlgItem(dlg, IDC_LINES));
        SendDlgItemMessageW(dlg, IDC_LINES, EM_SETSEL, 0, -1);
        return TRUE;
    }
    lines = value;
    EndDialog(dlg, IDOK);
    return TRUE;
}

void configure() {
    const auto result = DialogBoxParamW(reinterpret_cast<HINSTANCE>(&__ImageBase),
        MAKEINTRESOURCEW(IDD_SETTINGS), host._nppHandle, settingsProc, 0);
    if (result == IDOK) {
        wchar_t value[16]{};
        _itow_s(lines, value, _countof(value), 10);
        saveSetting(L"Lines", value);
    } else if (result == -1) {
        MessageBoxW(host._nppHandle, L"Could not open Blank Lines Settings.", name, MB_ICONERROR);
    }
}

bool isUntitled(UINT_PTR id) {
    // Real files have a path. Untitled names are localized by Notepad++.
    wchar_t title[MAX_PATH]{};
    const auto n = npp(NPPM_GETFULLPATHFROMBUFFERID, id);
    return n > 0 && n < MAX_PATH
        && npp(NPPM_GETFULLPATHFROMBUFFERID, id, reinterpret_cast<LPARAM>(title)) == n
        && !wcspbrk(title, L":/\\");
}

void initializeTab(UINT_PTR id) {
    if (!id || id != static_cast<UINT_PTR>(npp(NPPM_GETCURRENTBUFFERID))) return;
    const auto view = npp(NPPM_GETCURRENTVIEW);
    if (view != 0 && view != 1) return;
    HWND editor = view ? host._scintillaSecondHandle : host._scintillaMainHandle;
    auto sci = [editor](UINT msg, WPARAM w = 0, LPARAM l = 0) {
        return SendMessageW(editor, msg, w, l);
    };
    if (!editor || sci(SCI_GETLENGTH) || sci(SCI_GETMODIFY) || sci(SCI_GETREADONLY)
        || sci(SCI_CANUNDO) || sci(SCI_CANREDO) || !isUntitled(id)) return;
    if (std::find(excluded.begin(), excluded.end(), id) != excluded.end()) return;
    if (!enabled || lines == 1) {
        // Tabs created with the feature off or at one line should stay empty.
        excluded.push_back(id);
        return;
    }

    // The first empty line already exists. Keep this insertion undoable as one edit.
    const auto eol = sci(SCI_GETEOLMODE);
    std::vector<char> text(2 * (lines - 1) + 1);
    int length = 0;
    for (int line = 1; line < lines; ++line) {
        if (eol != SC_EOL_LF) text[length++] = '\r';
        if (eol != SC_EOL_CR) text[length++] = '\n';
    }
    sci(SCI_INSERTTEXT, 0, reinterpret_cast<LPARAM>(text.data()));
    // Do not mark a concurrent change from a different plugin as saved.
    if (id != static_cast<UINT_PTR>(npp(NPPM_GETCURRENTBUFFERID))
        || npp(NPPM_GETCURRENTVIEW) != view
        || sci(SCI_GETLENGTH) != length || sci(SCI_GETLINECOUNT) != lines) return;
    sci(SCI_GOTOPOS, 0);
    sci(SCI_SETSAVEPOINT);
}

void forgetClosed() {
    // Opening a file over an unused tab can silently discard the old buffer.
    excluded.erase(std::remove_if(excluded.begin(), excluded.end(), [](UINT_PTR id) {
        return npp(NPPM_GETPOSFROMBUFFERID, id) == -1;
    }), excluded.end());
}
} // namespace

extern "C" {
BOOL isUnicode() { return TRUE; }
void setInfo(NppData data) { host = data; }
const wchar_t* getName() { return name; }
FuncItem* getFuncsArray(int* count) { *count = _countof(commands); return commands; }
LRESULT messageProc(UINT, WPARAM, LPARAM) { return TRUE; }

void beNotified(SCNotification* event) {
    if (!event) return;
    const auto id = event->nmhdr.idFrom;
    switch (event->nmhdr.code) {
    case NPPN_SNAPSHOTDIRTYFILELOADED:
        excluded.push_back(id);
        break;
    case NPPN_READY:
        loadSettings();
        ready = true;
        initializeTab(npp(NPPM_GETCURRENTBUFFERID));
        break;
    case NPPN_BUFFERACTIVATED:
        if (ready) initializeTab(id);
        break;
    case NPPN_FILECLOSED:
    case NPPN_FILEOPENED:
        forgetClosed();
        break;
    case NPPN_BEFORESHUTDOWN:
        ready = false;
        break;
    case NPPN_CANCELSHUTDOWN:
        ready = true;
        break;
    }
}
}
