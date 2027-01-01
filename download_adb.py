"""Download official Google platform-tools (Windows) into ./platform-tools — run once."""
import os
import shutil
import urllib.request
import zipfile

URL = "https://dl.google.com/android/repository/platform-tools-latest-windows.zip"
HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    dest = os.path.join(HERE, "platform-tools")
    os.makedirs(dest, exist_ok=True)
    archive = os.path.join(dest, "platform-tools.zip")
    print("Downloading official Google platform-tools...")
    urllib.request.urlretrieve(URL, archive)
    print("Extracting adb.exe ...")
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            base = os.path.basename(name)
            if base in ("adb.exe", "AdbWinApi.dll", "AdbWinUsbApi.dll") and base:
                with z.open(name) as src, open(os.path.join(dest, base), "wb") as out:
                    shutil.copyfileobj(src, out)
                print("  ok:", base)
    os.remove(archive)
    print("Done. platform-tools ready in:", dest)


if __name__ == "__main__":
    main()
