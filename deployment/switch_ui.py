"""Switch the existing Space to Docker and verify the public response."""
import os
import time
from getpass import getpass
from pathlib import Path

import requests
from huggingface_hub import CommitOperationAdd, HfApi

SPACE = "Nrex/phishing-url-checker"
BASE = "5e1d08f07bde107f60be1023e98bafd4177d67e7"
URL = "https://nrex-phishing-url-checker.hf.space"
FILES = ("Dockerfile", "server.py", "README.md")


def verify():
    home = requests.get(URL + "/", timeout=15)
    if not home.ok or "<title>LinkLens" not in home.text:
        return False
    js = requests.get(URL + "/web/main.js", timeout=15)
    if not js.ok or "javascript" not in js.headers.get("Content-Type", ""):
        return False
    reply = requests.post(URL + "/scan", json={"url": "example.org"}, timeout=30)
    return reply.ok and reply.json().get("verdict") == "low"


def main():
    token = os.getenv("HF_TOKEN") or getpass("Hugging Face write token (press Enter): ")
    api = HfApi(token=token.strip())
    print("Checking Space revision…", flush=True)
    info = api.space_info(SPACE, timeout=30)
    if info.sha == BASE:
        folder = Path(__file__).resolve().parent
        api.create_commit(repo_id=SPACE, repo_type="space", parent_commit=BASE,
                          commit_message="Serve LinkLens directly using Docker",
                          operations=[CommitOperationAdd(path_in_repo=f, path_or_fileobj=folder / f)
                                      for f in FILES])
        print("Three deployment files updated. Waiting for the public homepage…", flush=True)
    elif info.sdk != "docker":
        raise RuntimeError("Space changed since inspection. No files replaced.")
    else:
        print("Docker already selected. Verifying without writing files.", flush=True)
    for _ in range(45):
        state = api.space_info(SPACE, timeout=30).runtime.stage
        print("Space", state, flush=True)
        if state == "RUNNING":
            try:
                if verify():
                    print("Verified LinkLens homepage, JavaScript and example.org prediction:", URL)
                    return
            except requests.RequestException:
                pass
        if state in ("BUILD_ERROR", "RUNTIME_ERROR", "CONFIG_ERROR"):
            break
        time.sleep(10)
    raise RuntimeError("Live check incomplete. Review https://huggingface.co/spaces/" + SPACE)


if __name__ == "__main__":
    main()
