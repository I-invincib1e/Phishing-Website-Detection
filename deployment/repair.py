"""Repair only the app entrypoint on the failed LinkLens Space revision."""
import os
from huggingface_hub import HfApi

space = "Nrex/phishing-url-checker"
failed = "51cc71ce53ea55bd012180d7f7d7f6340407d91d"


def main():
    api = HfApi(token=os.environ["HF_TOKEN"])
    print("Checking the deployed revision…", flush=True)
    info = api.space_info(space, timeout=30)
    if info.sha != failed:
        raise RuntimeError("The Space has changed. No files were overwritten. Check the Space status.")
    print("Uploading app.py…", flush=True)
    api.upload_file(repo_id=space, repo_type="space", path_or_fileobj="app.py",
                    path_in_repo="app.py", parent_commit=failed,
                    commit_message="Use Gradio's launcher for LinkLens instead of binding port 7860")
    print("Rebuild requested. Open https://huggingface.co/spaces/" + space, flush=True)


if __name__ == "__main__":
    main()
