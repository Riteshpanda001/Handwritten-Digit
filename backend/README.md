# Handwritten Digit Classifier — Backend

For full project documentation, architecture, API endpoints, and frontend setup, see the [root README](../README.md).

> **Note on Python Version:** Standardized on **Python 3.11** for Docker and production deployment on Render (`python:3.11-slim`). Local development is verified and supported on Python 3.11–3.13.

## Backend Commands

From the `backend/` directory:

1. **Create and activate a virtual environment**

   ```bash
   python -m venv venv
   ```

   - Windows (PowerShell): `.\venv\Scripts\Activate.ps1`
   - Windows (CMD): `venv\Scripts\activate.bat`
   - macOS / Linux: `source venv/bin/activate`

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**

   ```bash
   # Windows PowerShell
   Copy-Item .env.example .env

   # macOS / Linux
   cp .env.example .env
   ```

4. **Run the API server**

   ```bash
   uvicorn app.main:app --reload
   ```

5. **Run the test suite**

   ```bash
   python -m pytest
   ```
