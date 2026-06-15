# Streamlit Community Cloud Deployment

[Türkçe](DEPLOYMENT.tr.md)

## Deployment model

The Streamlit process starts the bundled FastAPI backend automatically when
`INVOICEFLOW_API_URL` is not configured. This keeps the public deployment to one Community
Cloud app while preserving the API boundary used by the dashboard.

Community Cloud installs:

- Python packages from `requirements.txt`
- Tesseract and its English/Turkish languages from `packages.txt`
- the Streamlit theme from `.streamlit/config.toml`

## Deploy from GitHub

1. Push the repository to GitHub.
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/).
3. Select **Create app**.
4. Choose repository `rubytaken/InvoiceFlow-AI`.
5. Choose branch `main`.
6. Set **Main file path** to `dashboard/streamlit_app.py`.
7. Open advanced settings and choose Python `3.11`.
8. Add optional secrets.
9. Deploy and wait for the dependency installation to finish.

Do not define `INVOICEFLOW_API_URL` for this deployment model.

## Optional secrets

Add secrets in the Community Cloud app settings. Root-level Streamlit secrets are available
to the application as environment variables.

```toml
INVOICEFLOW_NVIDIA_API_KEY = "replace_me"
INVOICEFLOW_NVIDIA_MODEL = "mistralai/mistral-medium-3.5-128b"
INVOICEFLOW_NVIDIA_VISION_MODEL = "minimaxai/minimax-m3"
```

For durable database records:

```toml
INVOICEFLOW_DATABASE_URL = "postgresql+psycopg://user:password@host/database"
```

Use a TLS-enabled database URL required by your provider. Never commit these values.

## Persistence

Community Cloud storage is ephemeral:

- SQLite records can be lost after restart or redeploy.
- Uploaded originals and generated exports can be lost after restart or redeploy.
- PostgreSQL makes structured records durable.
- Durable uploaded originals require an object-storage integration.

The default configuration is appropriate for a public portfolio demo. Docker Compose is the
recommended self-hosted option when all files must remain on the server.

## Verify the deployment

1. Open **Overview** and confirm the API status badge is green.
2. Switch between EN and TR in the sidebar.
3. Upload a text PDF and an image invoice.
4. Confirm extracted fields, warnings, and confidence values appear.
5. Open Documents, Analytics, Anomalies, and Export.
6. Download JSON, CSV, and Excel exports.

## Troubleshooting

**The app cannot connect to the API**

Remove `INVOICEFLOW_API_URL` from Community Cloud secrets and reboot the app.

**Tesseract language error**

Check the deployment log for `packages.txt` installation. The file must remain at the
repository root and include `tesseract-ocr-eng` and `tesseract-ocr-tur`.

**The app restarts during a large upload**

Use smaller files, reduce batch size, or self-host with Docker for more memory and storage.
The default application upload limit is 10 MB per file.

**Data disappeared**

This is expected with the default SQLite configuration on ephemeral hosting. Configure
PostgreSQL for durable records.

## Official references

- [Deploy an app on Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
- [App dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)
- [Secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)
