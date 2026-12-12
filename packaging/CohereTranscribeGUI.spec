# PyInstaller spec for the Windows release: one folder holding CohereTranscribeGUI.exe and its libraries.
# Build it with packaging\build_exe.ps1, which prepares the environment first.
import os
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

ROOT = os.path.dirname(SPECPATH)
sys.path.insert(0, ROOT)
from cohere_gui.app_icon import write_windows_icon

# The .exe's icon is made from the same drawing the window uses, so the two never drift apart.
WINDOWS_ICON = os.path.join(workpath, "app_icon.ico")
os.makedirs(workpath, exist_ok=True)
write_windows_icon(WINDOWS_ICON)

# Qt gives each window the icon of an .exe resource named IDI_ICON1, and the taskbar draws that one;
# without it Windows shows its generic icon. PyInstaller stores the icon only under the number 1, so the
# same images are also listed under that name (an icon-group resource points at the icon images by id).
from PyInstaller.utils.win32.icon import IconFile

QT_ICON_GROUP = os.path.join(workpath, "qt_icon_group.bin")
icon_file = IconFile(WINDOWS_ICON)
with open(QT_ICON_GROUP, "wb") as group:
    group.write(icon_file.grp_icon_dir() + icon_file.grp_icondir_entries(1))
RT_GROUP_ICON = 14

# transformers imports model code lazily by name, so PyInstaller cannot see it; the Cohere ASR model
# and the generic Auto* classes are listed explicitly.
hidden_imports = (
    collect_submodules("transformers.models.cohere_asr_v2")
    + collect_submodules("transformers.models.auto")
    + collect_submodules("transformers.generation")
)
# Silero's voice detection models and OpenCC's conversion tables are data files inside their packages.
# These packages read data files that ship beside their code.
datas = [data for package in ("silero_vad", "opencc", "kernels") for data in collect_data_files(package)]
datas.append((os.path.join(ROOT, "cohere_gui", "assets", "app_icon.svg"), "cohere_gui/assets"))
# transformers checks the installed versions of these packages when it is imported, so their metadata
# must travel with them; the list comes from transformers itself, so it follows its version.
from transformers.dependency_versions_check import pkgs_to_check_at_runtime

for package in ["transformers", "torch"] + [name for name in pkgs_to_check_at_runtime if name != "python"]:
    datas += copy_metadata(package)

analysis = Analysis(
    [os.path.join(ROOT, "CohereTranscribeGUI.py")],
    pathex=[ROOT],
    hiddenimports=hidden_imports,
    datas=datas,
    # Not used by the app, and large.
    excludes=["tkinter", "matplotlib", "IPython", "pytest", "tensorboard"],
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    exclude_binaries=True,
    name="CohereTranscribeGUI",
    console=False,
    icon=WINDOWS_ICON,
    resources=[f"{QT_ICON_GROUP},{RT_GROUP_ICON},IDI_ICON1,0"],
    upx=False,
)
COLLECT(exe, analysis.binaries, analysis.datas, name="CohereTranscribeGUI", upx=False)
