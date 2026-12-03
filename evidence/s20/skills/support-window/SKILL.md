---
name: support-window
description: Use when the client reports something broken on the live site (a bug, an error, a form that stopped working) and you must decide if it is a free fix under post-launch support or paid work. Not for new features or design changes.
---

Tools you may use: get_requests, get_project_status, search_sow

Steps:
1. Read the request with get_requests.
2. Call get_project_status to get the launch date and the days since launch.
3. Search the SOW for the support clause (search_sow "bug fixes support after launch").
4. Bug AND within the free support window: VERDICT: IN SCOPE, say how many days are left.
5. Bug after the window, or it is really a new feature: VERDICT: OUT OF SCOPE and say which clause.

Always: give the number of days since launch from the tool, not from your own date maths.
Never: call a new feature a bug to make it free, or draft a change order for a bug inside the window.
Ask a person first: if you cannot tell from the message whether it is a bug or a new feature.
