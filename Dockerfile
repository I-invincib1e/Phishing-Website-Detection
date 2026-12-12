FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN sed '/^matplotlib/,$d' requirements.txt > inference.txt && pip install --no-cache-dir -r inference.txt 'streamlit>=1.40,<2'
COPY src/ src/
COPY streamlit_app.py .
RUN useradd --create-home demo && mkdir -p output/models
USER demo
ENV OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
EXPOSE 8501
# Mount the trusted model at /app/output/models/modern_phishing_bundle.joblib
CMD ["sh", "-c", "exec streamlit run streamlit_app.py --server.address=0.0.0.0 --server.port=${PORT:-8501} --server.headless=true --browser.gatherUsageStats=false"]
