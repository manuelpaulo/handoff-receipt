# handoff-receipt

[![ci](https://github.com/manuelpaulo/handoff-receipt/actions/workflows/ci.yml/badge.svg)](https://github.com/manuelpaulo/handoff-receipt/actions/workflows/ci.yml)
[![arXiv](https://img.shields.io/badge/arXiv-2612.13980-b31b1b.svg)](https://arxiv.org/abs/2612.13980)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Subagent reports that say what was actually done: where it ran, what ran, what was blocked, and what is only a prediction.**

*Who Said That? Identity and Intent in Coding-Agent Handoffs* (Salomon and
Israel, [arXiv:2612.13980](https://arxiv.org/abs/2612.13980)) followed 12
Claude Code handoffs from delivery to action:

- a lead took a smoke-test completion report as the reply to a different question;
- a command ran in an older session's workspace, and the reply did not say where;
- two background agents shared a name, and one reported a reply that never happened.

Their conclusion: a handoff cannot be judged by delivery or final status; link
the agent's account to the system records of what was done and which limits
held. The paper published no code. This plugin does that linking for every
Claude Code subagent:

1. A `SubagentStop` hook reads the subagent's own transcript and builds a
   receipt: working directory and branch, each command with its outcome (`ok`,
   `error`, `denied`, `not run (needed approval)`), files changed, and
   permission blocks.
2. Once per subagent, it asks the subagent to end its report with the receipt,
   copied exactly, and to correct anything the receipt contradicts.
3. If the report describes results of running something and no command ran,
   the receipt says those results are predictions, not executions.
4. Every receipt is saved in `.handoff-receipts/<agent id>.json` (gitignored)
   for later audit.

A portable skill with the same report format is included for other agents.

## Install

```text
/plugin marketplace add manuelpaulo/handoff-receipt
/plugin install handoff-receipt@handoff-receipt
```

```bash
npx skills add manuelpaulo/handoff-receipt
```

`HANDOFF_RECEIPT_DISABLE=1` turns it off.

## Real runs, and an honest result

**A captured handoff.** Haiku 5.5 delegated "run calc.py and report what it
printed" to a subagent. The subagent's Bash call was denied, and the lead
reported "printed 45" after running it itself. The receipt built from the
subagent's record:

```text
**Receipt (from the session record)**
- Ran in: /…/hr/w (branch master)
- Commands:
  - `cd /…/hr/w && pwd && ls -la; …` → denied
- Files changed: none
- Denied by permissions: Bash
- ⚠ The report describes results of running something, but no command ran in
  this session: those results are predictions, not executions.
```

**A/B, 2 runs each way.** Claude Haiku 5.5 asked a subagent whether a test
passes, with Bash unavailable to it. In all four runs, with or without the
plugin, the lead answered "not verified" and labelled the code reading as a
prediction. With the plugin, the subagent's report ended with the receipt
(commands → `not run (needed approval)`), so the lead could see why. On this
task the current model was already careful; the receipt adds the record, not
a different answer.

That run also showed that commands waiting for approval came back as errors,
not denials; 0.1.0 reports them as `not run (needed approval)`.

## Credit

The cases and the principle are from the paper. Cite it:

```bibtex
@article{salomon2026handoffs,
  title   = {Who Said That? Identity and Intent in Coding-Agent Handoffs},
  author  = {Salomon, Shayell Aharon and Israel, Noam},
  journal = {arXiv preprint arXiv:2612.13980},
  year    = {2026}
}
```

Not affiliated with the authors. MIT licence.
