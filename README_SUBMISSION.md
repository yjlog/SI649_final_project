# Final Submission Notes

This project is structured to satisfy the SI 649 narrative visualization submission format as an explorable explainer with integrated interactive visualizations.

## Files to submit

- Online article entry point: `index.html`
- Static PDF source page: `static_submission.html`
- Implementation/backend: `main_merged.py`
- Supporting source files:
  - `part1/frontend/index.html`
  - `part1/frontend/css/style.css`
  - `part1/frontend/js/smallworld.js`
  - `network.html`
  - `part3.html`
  - `data/tmdb_5000_credits.csv`

## Before final Canvas submission

1. Deploy the project and replace the placeholder online URL in `index.html`.
2. Open the hosted page in an incognito window and verify that all interactive sections load.
3. Open `static_submission.html` in a browser and save it as a PDF for the static submission.
4. Upload the PDF or clear static pointer, plus the implementation files.

## Easiest public deployment

The current project uses a Python/FastAPI backend, so static hosting such as GitHub Pages is not enough by itself.

Recommended path:

1. Push this folder to a GitHub repository.
2. Create a new Render Web Service from that repository.
3. Render can use the included `requirements.txt` and `render.yaml`.
4. After deployment, copy the public Render URL into the placeholder banner in `index.html`.

## Notes

- The article now includes an integrated appendix section explaining the methodology and limitations.
- The page also includes print styles so a browser PDF export is more usable as a static submission artifact.
- `static_submission.html` is the cleanest source for the Canvas/static PDF version because it preserves the article narrative without depending on live interaction.
