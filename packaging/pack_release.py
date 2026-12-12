# coding:utf-8
"""Pack the built app folder into plain .zip files that Windows can open without extra software.

GitHub refuses release files of 2 GiB or more, and the app with its CUDA libraries is larger, so it is
split into several complete zips rather than one zip in pieces: Windows' own "Extract All" cannot join a
split zip, but it can open each of these. Every zip holds paths under the same top folder, so
extracting them all to one place rebuilds the app folder.

Usage: python pack_release.py <app folder> <archive name without .zip>
"""

import os
import sys
import zipfile

# Under GitHub's 2 GiB limit, with room for the zip's own headers and directory.
MAX_PART_BYTES = 1900 * 1024 * 1024
# The largest files go last, so the first part holds the .exe, its README and the small libraries.
LARGE_FILE_BYTES = 50 * 1024 * 1024


def main() -> int:
    app_folder, archive_stem = sys.argv[1], sys.argv[2]
    for path in pack(app_folder, archive_stem):
        print(f"{os.path.basename(path)}  {os.path.getsize(path) / 1024 ** 2:,.0f} MB")
    return 0


def pack(app_folder: str, archive_stem: str) -> list[str]:
    top_folder = os.path.basename(os.path.normpath(app_folder))
    parts = []
    archive = None
    for path, size in _files_in_packing_order(app_folder):
        if size > MAX_PART_BYTES:
            raise ValueError(f"{path} alone is larger than a release file may be")
        # What is written so far plus the file before compression bounds the part, whatever it holds.
        if archive is None or archive.fp.tell() + size > MAX_PART_BYTES:
            if archive is not None:
                archive.close()
            parts.append(f"{archive_stem}-part{len(parts) + 1}.zip")
            archive = zipfile.ZipFile(parts[-1], "w", zipfile.ZIP_DEFLATED, compresslevel=6)
        archive.write(os.path.join(app_folder, path), f"{top_folder}/{path.replace(os.sep, '/')}")
    archive.close()
    return _name_by_count(parts, archive_stem)


def _files_in_packing_order(app_folder: str) -> list[tuple[str, int]]:
    files = []
    for folder, _, names in os.walk(app_folder):
        for name in names:
            path = os.path.join(folder, name)
            files.append((os.path.relpath(path, app_folder), os.path.getsize(path)))
    return sorted(files, key=lambda file: (file[1] >= LARGE_FILE_BYTES, file[0]))


def _name_by_count(parts: list[str], archive_stem: str) -> list[str]:
    # The names say how many parts there are, so someone missing one can tell.
    if len(parts) == 1:
        final_names = [f"{archive_stem}.zip"]
    else:
        final_names = [f"{archive_stem}-part{index}of{len(parts)}.zip" for index in range(1, len(parts) + 1)]
    for part, final_name in zip(parts, final_names):
        os.replace(part, final_name)
    return final_names


if __name__ == "__main__":
    sys.exit(main())
