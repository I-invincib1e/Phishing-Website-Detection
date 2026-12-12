"""Run with streamlit run streamlit_app.py."""
from urllib.parse import urlsplit

import streamlit as st

from src.config import MODEL_BUNDLE_PATH

st.set_page_config(page_title="URL risk check", page_icon="🔍")
st.caption("MCA RESEARCH  /  PHISHING DETECTION")
st.title("Check a website address")
st.write("The server analyses the address without visiting the site. Avoid private links, tokens and personal details.")

if not MODEL_BUNDLE_PATH.is_file():
    st.warning("Predictions are offline. The trained model is missing from this deployment.")
    st.stop()

from src.predict_url import predict_url

with st.form("check", clear_on_submit=True):
    address = st.text_input("Website URL", placeholder="https://example.org", max_chars=2048).strip()
    submitted = st.form_submit_button("Check address", type="primary")

if submitted:
    try:
        parsed = urlsplit(address)
        if (parsed.scheme not in {"http", "https"} or not parsed.hostname
                or parsed.username is not None or any(c.isspace() for c in address)):
            raise ValueError
        _ = parsed.port
    except ValueError:
        st.error("Enter a complete HTTP or HTTPS address without embedded credentials.")
        st.stop()

    try:
        with st.spinner("Analysing address…"):
            result = predict_url(address)
    except Exception:
        st.error("Analysis failed. No assessment is available for this address.")
        st.stop()

    st.text(result["canonical_host"])
    st.metric("Risk assessment", result["risk_tier"])
    st.progress(float(result["phishing_probability"]),
                text=f"Adjusted risk score · {result['phishing_probability']:.1%}")
    st.caption("Research estimate only. A low score cannot establish that a site is safe.")
    if result["deception_flags"]:
        st.write("Indicators", result["deception_flags"])
    with st.expander("Model scores and hostname explanations"):
        st.json(result["component_scores"])
        st.table(result["top_shap_reasons"])
