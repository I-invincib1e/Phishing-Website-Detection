"""Run with python app.py using the deployment environment."""
import os
from urllib.parse import urlsplit

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
import gradio as gr
from src.predict_url import predict_url


def analyze(value):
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
        host.encode("idna")
        _ = parsed.port
    except ValueError:
        raise gr.Error("Use a valid HTTP or HTTPS domain without passwords.") from None

    result = predict_url(url)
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

if __name__ == "__main__":
    demo.launch()
