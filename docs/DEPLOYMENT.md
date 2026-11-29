# Deployment guide

**Current status:** prepared for a **private preview only**. Public hosting is not approved.

## Selected target

Streamlit Community Cloud is the simplest fit for this Streamlit portfolio prototype. It supports a private app sourced from a private GitHub repository, Python version selection, and invite-based viewers. Its current service is free, with shared resource limits and platform terms that should be checked at deployment time. See the [deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), [private app sharing](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app), [dependency guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies), and [resource guidance](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app).

## Owner setup for a private preview

1. Complete native Git status/diff review and choose the reviewed branch/repository. The current working tree is not clean; do not deploy directly from it.
2. Push the owner-approved release candidate to a private GitHub repository. This project task does not create or publish that repository.
3. In Streamlit Community Cloud, create an app using the approved repository, branch, and root entry point `app.py`.
4. In advanced settings, select Python 3.12.
5. Keep app visibility private and invite only intended reviewers. Private app viewers must sign in. Streamlit documents that a private app viewer also has access to analytics for public apps in that workspace; review that consequence before inviting anyone.
6. The current application requires no API key, environment variable, or Streamlit secret. Leave the secrets field empty. Do not add `.streamlit/secrets.toml` for Open-Meteo.
7. Confirm the deployment build succeeds, then check `https://<app-subdomain>.streamlit.app/_stcore/health` returns `ok`. Visit Overview, Climate Intelligence, Supplier Risk, and Scenario Simulator. Do not submit the climate form unless verifying external API behavior is intended.

## Security boundary

The app has a 30-second HTTP timeout, a combined selected/reference climate request cap of 1,460 days, and a six-hour cache limited to 12 entries. A climate submission still makes sequential requests for up to six synthetic locations. These controls reduce oversized and repeated requests; they are **not** authentication or a per-user/global rate limit.

Do not change visibility to public until the owner has selected and verified an access and abuse-control design that protects the app itself (identity/access control plus request/resource limiting and monitoring). No application-level login, global limiter, reverse proxy, or provider-specific public-security policy is included in this candidate. No real supplier data or locations may be entered.

## Rollback

Keep the preview private until the owner accepts the build. If a deployed revision fails, use the hosting workspace to stop or delete the app, or restore the previously reviewed source revision through the owner's GitHub workflow and redeploy it. Verify the health endpoint and all pages after rollback. Keep no secrets in source control; none are required by the current app.

## Reproducible local setup

Follow the Windows setup in the root `README.md`. Runtime installs use `requirements.txt`; development checks use `requirements-dev.txt`. The top-level versions are pinned, but the transitive dependency graph is not hash-locked, so builds are not byte-for-byte reproducible.
