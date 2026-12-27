---
name: dashboard
description: Open the PDCA Learning dashboard for this PC, review local first-attempt results and compare lesson retrieval between the initial snapshot and live notes. Use for PDCA reports and learning feedback.
---

Find the plugin root two levels above this skill directory. Run the bundled `pdca.py dashboard` with Python 3.10+ in the background. Use `python -I -B -S -X utf8` on Windows and `python3 -I -B -S -X utf8` on Unix. If the local service is already listening, verify its /api/health response identifies PDCA Learning. Give the user the loopback link http://127.0.0.1:18765/. Never expose the service to a network or share raw records. Keep first-attempt outcomes separate from hook activity and search hits. No data means insufficient evidence.
