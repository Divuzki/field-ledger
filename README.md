# Field Ledger
Run PostgreSQL with `docker compose up -d --wait`, install `pip install -r requirements.txt`, then run `npm ci` and `npm run build`. Run `python manage.py seed` and `python manage.py runserver 127.0.0.1:8075`. Open http://127.0.0.1:8075 in Chromium. The two roles are local demo identities.

## Try the conflict
Open one inspector context and a separate supervisor context while online. Disconnect the inspector using browser network controls, save an exit finding and reload. Edit the same item as supervisor, reconnect the inspector and choose a combined finding.

## Decision record
Persist the operation and base revision in IndexedDB before calling the API. PostgreSQL serializes edits per checklist item. A stale base returns the server snapshot. Store each operation result so a lost response can be replayed. A resolution is a new operation against the conflicting revision. A service worker caches the shell for offline reloads.

## Verification
With a fresh database and server running, install Playwright (`pip install playwright` and `playwright install chromium`) and run `python test_browser.py`. For a local PostgreSQL server set PGDATABASE, PGUSER, PGPASSWORD, PGHOST and PGPORT.
