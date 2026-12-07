import argparse
import os
import nbformat
from nbclient import NotebookClient

parser = argparse.ArgumentParser()
parser.add_argument("--as-of", required=True)
parser.add_argument("--summary-only", action="store_true")
args = parser.parse_args()
os.environ["UPLIFT_AS_OF"] = args.as_of
os.environ["UPLIFT_BASE_DIR"] = os.getcwd()
os.environ["UPLIFT_SUMMARY_ONLY"] = "1" if args.summary_only else "0"
notebook = nbformat.read("code/uplift_review_pipeline.ipynb", as_version=4)
if args.summary_only:
    stop = next((i for i, cell in enumerate(notebook.cells) if "summary-only-stop" in cell.metadata.get("tags", [])), None)
    if stop is None:
        raise RuntimeError("The summary-only stop cell is missing from the notebook.")
    notebook.cells = notebook.cells[:stop + 1]
client = NotebookClient(
    notebook,
    timeout=900,
    iopub_timeout=120,
    kernel_name="python3",
    resources={"metadata": {"path": "."}},
)
client.execute()
if not args.summary_only and args.as_of == "2026-11-10":
    nbformat.write(notebook, "code/uplift_review_pipeline_executed.ipynb")
print(f"Completed {'baseline summary' if args.summary_only else 'full run'}: {args.as_of}")
