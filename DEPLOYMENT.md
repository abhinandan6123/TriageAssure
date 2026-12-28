# Deployment notes

## Scope

Deploy only the `product/` FastAPI application for the research-console demo. The experiment runners and notebooks are not part of the web process.

## Container

The repository includes `product/Dockerfile` and `product/compose.yaml`. Build from the repository root:

```bash
docker compose -f product/compose.yaml up --build
```

## Before public exposure

- Add authentication and authorization if the console is not strictly public-demo data.
- Keep secrets in the hosting provider's environment-variable manager; never commit `.env` files.
- Restrict filesystem access to intended result artifacts.
- Add rate limiting, security headers, structured logging and monitoring.
- Decide whether persistence is required; this prototype currently reads local project artifacts.
- Configure HTTPS and a health check for the chosen hosting platform.
- Re-run tests and smoke checks after deployment.

No production deployment has been performed as part of this repository preparation.
