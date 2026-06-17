# Screenshots

The README references two images that should live in this folder:

- `screenshot-list.png` — the main list view with applications and timeline panel
- `screenshot-dashboard.png` — the dashboard with charts

To regenerate them:

1. Run the backend: `uvicorn backend.app:app --reload`
2. Run the frontend: `cd frontend && npm run dev`
3. Visit http://localhost:5173, take screenshots of each view
4. Save them in this folder with the names above

The README will pick them up automatically on GitHub.
