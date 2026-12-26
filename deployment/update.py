"""Update the existing LinkLens frontend in one commit without uploading a model."""
from getpass import getpass
import os
from huggingface_hub import HfApi

SPACE = "Nrex/phishing-url-checker"
FILES = ["app.py", "web/index.html", "web/style.css", "web/main.js",
         "web/jsQR.js", "web/jsQR-LICENSE.txt"]


def main():
    token = os.getenv("HF_TOKEN") or getpass("Hugging Face write token: ")
    api = HfApi(token=token.strip())
    print("Checking Space and current revision…", flush=True)
    info = api.space_info(SPACE, timeout=30)
    if info.sdk != "docker" or not any(
        f.rfilename == "output/models/modern_phishing_bundle.joblib" for f in info.siblings
    ):
        raise RuntimeError("Expected the existing Docker Space and trained model.")
    print("Updating interface only. Previous revision", info.sha, flush=True)
    api.upload_folder(repo_type="space", repo_id=SPACE, folder_path=".",
                      allow_patterns=FILES, parent_commit=info.sha,
                      commit_message="Launch LinkLens with plain-language link reviews")
    print("Build requested. Check https://huggingface.co/spaces/" + SPACE, flush=True)


if __name__ == "__main__":
    main()
