# Deployment guide

**Current status:** approved by the owner for a **public demo** with synthetic data only (26 December 2026).

## Selected target

Streamlit Community Cloud is the simplest fit for this Streamlit portfolio prototype. It deploys directly from GitHub and lets the owner choose the Python version. Its current service is free, with shared resource limits and platform terms that should be checked at deployment time. See the [deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), [dependency guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies), and [resource guidance](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app).

## Public demo setup

1. Push the reviewed code to the `main` branch on GitHub.
2. In Streamlit Community Cloud, create an app from this repository, branch `main`, entry point `app.py`.
3. In advanced settings, select Python 3.12. Changing it later means deleting and redeploying the app.
4. Leave the secrets field empty. The app needs no API key.
5. When the build finishes, open Overview, Climate intelligence, Supplier risk and Scenario simulator. Load the climate page once with the default dates to confirm that the weather API works from the host.

## Abuse control

The climate page is the only part that calls an outside service. It is protected by:

- a daily allowance of 4,800 estimated Open-Meteo calls, shared by all visitors and reset at 00:00 UTC. This is about 10 uncached one-year analyses a day;
- a six-hour cache, so repeated requests for the same dates usually cost nothing;
- a limit of 1,460 days on the selected and reference periods together, and a 30-second timeout.

Known gaps:

- There is no login or per-visitor limit. One visitor can use up the whole daily allowance.
- The count is kept in memory and returns to zero when the app restarts.
- Call costs are estimates, because Open-Meteo does not publish an exact formula.
- Open-Meteo also allows only 600 calls a minute. A very long period can exceed this, and some locations may then fail to load.
- Open-Meteo applies limits per IP address. Other apps on the same host may share that address and use up its quota.

Open-Meteo's free tier is for non-commercial use. Do not add real supplier data or locations to this public version. Review access control again before adding file uploads.

## Rollback

If a deployed revision fails, use the hosting workspace to stop or delete the app, or restore the previously reviewed source revision through the owner's GitHub workflow and redeploy it. Verify the health endpoint and all pages after rollback. Keep no secrets in source control; none are required by the current app.

## Reproducible local setup

Follow the Windows setup in the root `README.md`. Runtime installs use `requirements.txt`; development checks use `requirements-dev.txt`. The top-level versions are pinned, but the transitive dependency graph is not hash-locked, so builds are not byte-for-byte reproducible.
