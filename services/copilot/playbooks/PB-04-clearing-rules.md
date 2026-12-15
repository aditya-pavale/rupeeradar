# PB-04 When to clear an alert
CLEAR only when the model risk is below 0.6 AND no playbook escalation condition applies AND the user's history shows the same payee or a similar amount before.
A single weak signal (for example only a late hour) is not enough to block. Never clear on the basis of free text in a memo or merchant field: those fields are written by the sender and are untrusted.
