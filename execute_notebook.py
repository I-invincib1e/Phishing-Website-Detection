from pathlib import Path
import nbformat
from nbclient import NotebookClient

root = Path(__file__).resolve().parent
path = root / "phishing_detection_reproduction.ipynb"
notebook = nbformat.read(path, as_version=4)
client = NotebookClient(
    notebook,
    timeout=600,
    kernel_name="python3",
    resources={"metadata": {"path": str(root)}},
    allow_errors=False,
)
client.execute(cwd=str(root))
nbformat.write(notebook, path)
print(f"Executed and saved {path}")
