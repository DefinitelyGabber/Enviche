# Enviche — Multi-API Environment Status Dashboard

Enviche is a Python-based Command Line Interface (CLI) tool that correlates IP geolocation (`ipapi.co`) and real-time meteorological telemetry (`OpenWeatherMap`) over HTTPS to evaluate physical site conditions prior to network provisioning, dispatching automated Markdown status alerts to **Cisco Webex Teams** and running automated unit tests via **Jenkins**.

## Repository Structure
- `main.py` — Core CLI dashboard, REST API integrations, readiness threshold evaluator, and Webex alert dispatcher.
- `test_main.py` — Automated `unittest` suite with mocked HTTP responses for CI/CD verification.
- `Jenkinsfile` — Declarative Jenkins pipeline for automated checkout, dependency installation, and unit testing.
- `requirements.txt` — Python package dependencies (`requests`, `python-dotenv`).
- `.env.example` — Environment variable template for API keys and tokens.

## Setup & Usage

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/DefinitelyGabber/Enviche.git](https://github.com/DefinitelyGabber/Enviche.git)
   cd Enviche