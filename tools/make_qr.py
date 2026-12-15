"""Install QR codes for the Zepp app (Profile > device > Developer Mode > Scan).

The Zepp app installs a package from a `zpkd1://<host>/<path>` link, the form Zepp's own `zeus preview --local` prints.
The link points at the package's raw file in this public repository.
Run: python3 make_qr.py <owner/repo> <branch>
"""
import sys
from pathlib import Path

import qrcode

ROOT = Path(__file__).resolve().parent.parent


def main(repo: str, branch: str) -> None:
    for pkg in sorted((ROOT / "install").glob("*.zip")):
        url = f"zpkd1://raw.githubusercontent.com/{repo}/{branch}/install/{pkg.name}"
        img = qrcode.make(url, box_size=10, border=4)
        out = pkg.with_suffix(".qr.png")
        img.save(out)
        print(out.name, url)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
