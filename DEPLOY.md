# Update LinkLens

For the original Gradio Space, first run deployment/SwitchUI.ipynb or use `python deployment/switch_ui.py`. This changes the Space SDK to Docker and checks the public homepage, JavaScript and a prediction. The old Repair notebook targets a previous revision and cannot switch the homepage. Use the updater below for subsequent Docker UI changes.

[Update the existing Nrex Space in Colab](https://colab.research.google.com/github/I-invincib1e/Phishing-Website-Detection/blob/main/deployment/Update.ipynb) once this change is merged. Run the single cell. The updater only sends app.py and the web assets, preserving the model. A Space rebuild briefly interrupts access. Alternatively run `python deployment/update.py` with the deployment environment active.

The public interface uses FastAPI with the existing Gradio API mounted behind it. The middle verdict combines both caution tiers and any lower score with a rule warning. The model and original numerical thresholds are unchanged. QR images stay in the browser using [jsQR 1.4.0](https://www.npmjs.com/package/jsqr/v/1.4.0) under the included Apache 2.0 license. Print to PDF depends on browser support.

## Create a separate Space


[Open the publishing notebook in Colab](https://colab.research.google.com/github/I-invincib1e/Phishing-Website-Detection/blob/main/deployment/Publish.ipynb).
Run all cells on a CPU runtime. Enter a Hugging Face write token only in the masked prompt.
The notebook checks out the tested revision and creates a new public Space named
`phishing-url-checker`. It stops if the name is taken. The Space contains the model and
inference files. The training CSV and academic reports stay out of the upload.

## Local alternative

Use a fresh Python 3.12 virtual environment from the repository root. The deployment
requirements replace the full research environment for these commands.

```sh
python -m pip install -r deployment/requirements.txt
python -m unittest discover -s tests
python -m unittest deployment.test_demo
python -m uvicorn deployment.server:application --port 7860
```

Stop the local server before running `python deployment/publish.py`. Set HF_TOKEN
privately or enter the token at the prompt. If a Space already exists, change the name
in the script before creating a new one. Check the build logs at the printed URL.

## Rebuilding

Run `python -m src.train_demo` in the same deployment environment to download
[PhiUSIIL](https://doi.org/10.24432/C5JQ3F) and replace the bundled file.
Only load trusted joblib files. The original demo bundle SHA-256 is
`e09657c7caff7ca5358a2f92cabc57ea62dfb72ce8310eac8be944a45c7eb5fc`.
The training script omits the unused raw-URL reference models. The hostname stack
had accuracy 0.8763 and F1 0.8542 on 49,342 held-out URLs after grouping by domain.
Those metrics exclude the extra URL rules. They do not establish safety on live traffic.
