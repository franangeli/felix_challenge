# newstracker (backend)

Python package shared by the API, the CLI and the Airflow tasks. See the root `README.md` to run the platform.

Dev loop (optional, needs [uv](https://docs.astral.sh/uv/)):

```bash
cd backend
uv sync
uv run pytest            # unit tests; DB tests run when DATABASE_URL points to a Postgres
uv run ruff check .
```
