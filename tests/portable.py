"""Test a packaged plugin in clean copies of the matching Notepad++ edition."""

import hashlib
import io
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import smoke


CHECKSUMS = {
    "8.9.6.4": {
        "x86": "93f19ca5a5f2b857dd9397d080b5bfc3552e72bea26e4beb701efea2101f3ac0",
        "x64": "7b3618195757eed0d47debc28661fe998e68d3822a06a3621ee669ee358fc952",
        "arm64": "9980f988e633ec3bbbbc23d28ef041381d4d299a20e49f3f9f771d00c2a26c50",
    },
    "8.9.9.1": {
        "x86": "7b48fceec762e80c2bc781a59739403f7af8b6136ed0ffc369a2680c535ab78a",
        "x64": "cbcefa34677e10fe6dd19802f7d6b3b9860cd6de62afeaae7680e09c51b47779",
        "arm64": "de0c5d1f15ccbdeac05421e1c282cb3d7e2da97bac674efa576d8ace04a5f20b",
    },
}


def test(arch, package):
    suffix = "" if arch == "x86" else "." + arch
    print("Package SHA-256", hashlib.sha256(package.read_bytes()).hexdigest(), flush=True)
    for version, hashes in CHECKSUMS.items():
        name = f"npp.{version}.portable{suffix}.zip"
        url = f"https://github.com/notepad-plus-plus/notepad-plus-plus/releases/download/v{version}/{name}"
        print(f"Testing Notepad++ {version} ({arch})", flush=True)
        with urllib.request.urlopen(url, timeout=90) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != hashes[arch]:
            raise ValueError(f"Checksum mismatch for {name}")
        with tempfile.TemporaryDirectory(prefix="NppBlankLines-") as tmp:
            root = Path(tmp)
            with zipfile.ZipFile(io.BytesIO(data)) as app:
                app.extractall(root)
            with zipfile.ZipFile(package) as plugin:
                if plugin.namelist() != ["NppBlankLines.dll"]:
                    raise ValueError("Expected one DLL at the root of the ZIP")
                plugin.extractall(root / "plugins" / "NppBlankLines")
            smoke.run(root)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or sys.argv[1] not in ("x86", "x64", "arm64"):
        raise SystemExit("Usage: python -B tests/portable.py <x86|x64|arm64> <plugin.zip>")
    test(sys.argv[1], Path(sys.argv[2]))
