"""Run the main notebook and reuse its exported results until the inputs change."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

import pandas as pd

ROOT = Path(__file__).resolve().parent
NOTEBOOK = ROOT / "Main_Notebook.ipynb"
INPUT = ROOT.parent / "acdc_clean.csv"
CACHE = ROOT / ".cache"
EXPORT = CACHE / "acdc_segments.csv"
MANIFEST = CACHE / "manifest.json"


def fingerprint():
    digest = hashlib.sha256()
    for path in (NOTEBOOK, INPUT):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def cache_valid():
    try:
        manifest = json.loads(MANIFEST.read_text())
        return (manifest["source_sha256"] == fingerprint()
                and manifest["export_sha256"] == hashlib.sha256(EXPORT.read_bytes()).hexdigest())
    except (OSError, ValueError, KeyError):
        return False


def execute_notebook():
    """Execute the actual notebook in an isolated working folder."""
    with tempfile.TemporaryDirectory(prefix="group98-") as tmp:
        work = Path(tmp)
        (work / "data").mkdir()
        shutil.copy2(INPUT, work / "data" / INPUT.name)
        notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
        # Run the notebook's code cells in order. The source remains the single
        # implementation of preprocessing, clustering, naming and export.
        namespace = {"__name__": "__main__", "display": lambda *args, **kwargs: None}
        previous = Path.cwd()
        try:
            os.chdir(work)
            for index, cell in enumerate(notebook["cells"]):
                if cell["cell_type"] == "code":
                    source = "".join(cell["source"])
                    exec(compile(source, f"{NOTEBOOK.name}:cell_{index}", "exec"), namespace)
                    if "plt" in namespace:
                        namespace["plt"].close("all")
        finally:
            os.chdir(previous)
        result = work / EXPORT.name
        if not result.exists():
            raise RuntimeError("The main notebook did not create acdc_segments.csv.")
        data = pd.read_csv(result)
        required = {"member_id", "segment", "segment_name", "cluster_value",
                    "cluster_behaviour", "cluster_service"}
        if not required <= set(data.columns) or data.member_id.duplicated().any():
            raise ValueError("The notebook export is missing labels or has duplicate members.")
        CACHE.mkdir(exist_ok=True)
        shutil.copy2(result, EXPORT)
        MANIFEST.write_text(json.dumps({
            "source_sha256": fingerprint(),
            "export_sha256": hashlib.sha256(EXPORT.read_bytes()).hexdigest(),
            "source": NOTEBOOK.name,
        }, indent=2))


def load_export():
    if not cache_valid():
        # Limit numerical library threads in the notebook kernel for predictable runs.
        env = os.environ.copy()
        for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
            env[key] = "2"
        env["MPLBACKEND"] = "Agg"
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--execute"],
                       cwd=ROOT, env=env, check=True)
    return pd.read_csv(EXPORT)


if __name__ == "__main__":
    if "--execute" in sys.argv:
        execute_notebook()
    else:
        load_export()
        print(f"Notebook export ready: {EXPORT}")
