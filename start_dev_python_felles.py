"""Offline preflight for the isolated MolStat development environment."""
import os
import site
import sys
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent
    runtime = root.parent / "runtime"
    if sys.version_info[:2] != (3, 14):
        raise RuntimeError("Python FELLES 3.14 required")
    expected = Path(os.environ["LOCALAPPDATA"]) / "MolStat-Dev" / "repository"
    if root != expected.resolve():
        raise RuntimeError("Unexpected development repository location")
    if any(n == "molstat" or n.startswith("molstat.") for n in sys.modules):
        raise RuntimeError("Open a fresh Python FELLES session first")
    sys.path.insert(0, site.getusersitepackages())
    sys.path.insert(0, str(root / "src"))
    import molstat
    if not Path(molstat.__file__).resolve().is_relative_to(root / "src" / "molstat"):
        raise RuntimeError("Wrong MolStat import")
    import PyQt6
    import websocket
    import xlsxwriter
    from molstat.lvms.config import load_app_config
    from molstat.lvms.flow_sample_adapter import FlowSampleAdapter
    config = load_app_config(runtime / "lvms-config.json", repository_root=root)
    if (config.profile_directory != runtime / "edge-profile"
            or config.download_directory != runtime / "downloads"):
        raise RuntimeError("Development configuration is not isolated")
    print("MolStat-Dev: preflight OK")
    print("Source:", molstat.__file__)
    print("No LVMS requests sent.")
    return 0
