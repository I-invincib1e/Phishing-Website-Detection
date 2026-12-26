"""Publish a minimal public Docker Space. Run from the project root."""
from getpass import getpass
import os
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from huggingface_hub import HfApi


def main():
    files = [
        "web/index.html", "web/style.css", "web/main.js", "web/jsQR.js", "web/jsQR-LICENSE.txt",
        "app.py", "src/config.py", "src/url_features.py", "src/predict_url.py",
        "output/models/modern_phishing_bundle.joblib",
        "deployment/requirements.txt", "deployment/README.md",
        "deployment/Dockerfile", "deployment/server.py",
    ]
    with TemporaryDirectory() as folder:
        for name in files:
            dest = Path(folder) / name.removeprefix("deployment/")
            dest.parent.mkdir(parents=True, exist_ok=True)
            copyfile(name, dest)
        api = HfApi(token=os.getenv("HF_TOKEN") or getpass("Hugging Face write token: "))
        repo = api.whoami()["name"] + "/phishing-url-checker"
        api.create_repo(repo_id=repo, repo_type="space", space_sdk="docker",
                        private=False, exist_ok=False)
        api.upload_folder(folder_path=folder, repo_id=repo, repo_type="space")
        print(f"https://huggingface.co/spaces/{repo}")


if __name__ == "__main__":
    main()
