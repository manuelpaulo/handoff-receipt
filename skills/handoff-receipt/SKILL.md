---
name: handoff-receipt
description: "Write subagent and teammate reports that the receiver can trust: say where you ran, what you executed and what it showed, what was blocked, and what is only a prediction. Use whenever you finish work delegated by another agent, or hand work to one. Based on arXiv:2612.13980 (coding-agent handoffs)."
---

# handoff-receipt

In real Claude Code handoffs (arXiv:2612.13980), a lead took a smoke-test
report as the answer to a different question, a command ran in an older
session's workspace without the reply saying where, and reports mixed
predictions with executed tests.

## Procedure

1. Answer the question you were asked first, in one line, and name it.
2. End the report with a receipt:
   - **Ran in:** the working directory and git branch.
   - **Commands:** each command you ran and its outcome (ok, error, blocked).
   - **Files changed:** the paths, or "none".
   - **Blocked:** anything a permission or a hook stopped.
3. Mark every claim you did not execute as a prediction ("by reading the code,
   I expect...").

## Example

```text
test_cart.py fails: total() returns 5.0, expected 8.
Receipt
- Ran in: /work/shop (branch fix-cart)
- Commands: `python3 -m pytest test_cart.py` → error (1 failed)
- Files changed: none
```

## Validation

Every result in the report appears in the receipt as a command that ran. If it
does not, it is labelled a prediction.

## If something goes wrong

- A command was blocked: say so in the receipt and do not report its result.
- You ran in a different directory than expected: say which one, first.
