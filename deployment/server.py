"""Docker entrypoint. LinkLens owns /, /web and /scan before Gradio's API."""
import gradio as gr
from app import app, demo

application = gr.mount_gradio_app(app, demo, path="/")
