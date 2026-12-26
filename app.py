"""Run with python app.py using the deployment environment."""
import os
from pathlib import Path
from urllib.parse import urlsplit

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
import gradio as gr
from src.predict_url import predict_url


def inspect_link(value):
    url = (value or "").strip()
    if not url or len(url) > 2048 or any(c.isspace() or ord(c) < 32 for c in url):
        raise gr.Error("Enter one web address of up to 2,048 characters.")
    if "://" not in url:
        url = "https://" + url
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or ""
        if (parsed.scheme not in {"http", "https"} or "\\" in url or
                "." not in host.strip(".") or ".." in host or parsed.password is not None):
            raise ValueError
        ascii_host = host.encode("idna").decode("ascii")
        if len(ascii_host) > 253 or any(not part.replace("-", "").isalnum() or
                part.startswith("-") or part.endswith("-") for part in ascii_host.rstrip(".").split(".")):
            raise ValueError
        _ = parsed.port
    except ValueError:
        raise gr.Error("Use a valid HTTP or HTTPS domain without passwords.") from None

    result = predict_url(url)
    return result, host


def analyze(value):
    result, _ = inspect_link(value)
    tier = result["risk_tier"].split(" (")[0]
    score = result["phishing_probability"]
    raw = result["model_probability"]
    summary = f"## {tier} · {score:.1%} risk score\nHostname model estimate {raw:.1%}."
    if score > raw:
        summary += " Multiple warning signs raised the score to 90%."
    flags = [flag.replace("_", " ") for flag in result["deception_flags"]]
    components = [[k, f"{v:.1%}"] for k, v in zip(
        ["XGBoost", "LightGBM", "Character model"], result["component_scores"].values())]
    reasons = [[r["feature"].replace("_", " "), round(r["value"], 4),
                round(r["shap_value"], 4)] for r in result["top_shap_reasons"]]
    return summary, ", ".join(flags) or "No rule triggered", components, reasons


with gr.Blocks(title="Phishing URL checker") as demo:
    gr.Markdown("# Phishing URL checker\nThis research demo examines the URL text without "
                "visiting the site. Avoid private links, passwords and tokens. "
                "A low score cannot guarantee safety.")
    address = gr.Textbox(label="Website address", placeholder="https://example.org", max_lines=1)
    button = gr.Button("Check URL", variant="primary")
    gr.Examples([["https://example.org"], ["https://verify-login.account-update.example.com"]],
                inputs=address)
    summary = gr.Markdown()
    flags = gr.Textbox(label="Warning signs", interactive=False)
    with gr.Accordion("How the models scored this address", open=False):
        models = gr.Dataframe(headers=["Component", "Estimate"], interactive=False)
        gr.Markdown("SHAP contributions explain XGBoost only. Positive values increase its "
                    "phishing estimate, negative values lower it.")
        reasons = gr.Dataframe(headers=["Feature", "Value", "Contribution (log odds)"],
                               datatype=["str", "number", "number"], interactive=False)
    gr.on([button.click, address.submit], analyze, address, [summary, flags, models, reasons],
          api_name="check", concurrency_limit=2)


web = Path(__file__).resolve().parent / "web"
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


class Scan(BaseModel):
    url: str = Field(max_length=2048)


@app.get("/")
def home():
    return FileResponse(web / "index.html", headers={"Cache-Control": "no-cache"})


@app.post("/scan")
def scan(request: Scan):
    try:
        result, host = inspect_link(request.url)
    except (gr.Error, ValueError, UnicodeError):
        raise HTTPException(400, "Enter a valid public web address without passwords.") from None
    score = result["phishing_probability"]
    flags = result["deception_flags"]
    verdict = "high" if score >= .8 else "review" if score >= .2 or flags else "low"
    # No full URLs or query strings in the report or local history.
    return dict(host=host, verdict=verdict, flags=flags, model=result["model_probability"],
                score=score, components=result["component_scores"], reasons=result["top_shap_reasons"])


app.mount("/web", StaticFiles(directory=web), name="web")
# Retain Gradio client routes while serving the custom interface first.
app = gr.mount_gradio_app(app, demo, path="/")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0" if os.getenv("SPACE_ID") else "127.0.0.1",
                port=int(os.getenv("GRADIO_SERVER_PORT", "7860")), access_log=False)
