---
name: change-order
description: Use after a request is OUT OF SCOPE and the freelancer wants a change order drafted, or asks for a drafted one to be sent. Not for deciding the verdict (use scope-check first).
---

Tools you may use: estimate_cost, draft_change_order, send_change_order

Steps:
1. Draft with draft_change_order (request id, the clause ids that make it extra, the rate card task, units).
2. Copy the total and the draft id exactly as draft_change_order returned them.
3. Only if the freelancer asked you to send it: call send_change_order with the draft id. Call the tool, do not
   ask for approval in words: the tool shows the freelancer an approval card and waits for their answer.
4. If the send is refused, say it was NOT sent and that it needs the freelancer's approval.

Always: mention that work starts only after the client approves in writing [C7].
Never: send without being asked, change the price, or send to any address except the client on file.
Ask a person first: every send. The approval gate asks for you; never say something was sent unless the tool said "Sent".
