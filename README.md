# SI649 Final Project

This repository contains our SI 649 narrative visualization final project:

**Six Degrees of Separation**

It is structured as an explorable explainer with integrated interactive visualizations. The project combines:

- a small-world experiment explainer
- network analysis of an actor collaboration graph
- an interactive shortest-path search in an actor-movie network

## Main files

- `index.html` — integrated article / explorable explainer
- `main_merged.py` — FastAPI backend serving both data and the article
- `requirements.txt` — Python dependencies
- `render.yaml` — Render deployment config
- `data/tmdb_5000_credits.csv` — project dataset

## Local run

```powershell
python main_merged.py
```

Then open:

```text
http://localhost:8000/
```

## Deployment

This project is set up for deployment on Render as a Python web service.

Use:

- Build command: `pip install -r requirements.txt`
- Start command: `python main_merged.py`

`main_merged.py` reads the port from the `PORT` environment variable, which is required by Render.

## Optional environment variable

- `TMDB_API_KEY`

If this is not set, the project still works, but image enrichment and some movie/person metadata fall back to default placeholders.
