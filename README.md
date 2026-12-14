# handoff-receipt

[![ci](https://github.com/manuelpaulo/handoff-receipt/actions/workflows/ci.yml/badge.svg)](https://github.com/manuelpaulo/handoff-receipt/actions/workflows/ci.yml)
[![arXiv](https://img.shields.io/badge/arXiv-2612.13980-b31b1b.svg)](https://arxiv.org/abs/2612.13980)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Subagent reports that say what was actually done: where it ran, what ran, what was blocked, and what is only a prediction.**

## In plain words

**The problem.** AI assistants can hand jobs to helper assistants and then
pass on what the helpers reported. The paper followed such handoffs and
found reports answering the wrong question, commands run in the wrong
place, and replies that never happened.

**Why it matters.** You only see the final message. If a helper said "the
test passed" but never actually ran it, the claim travels upward as if it
were fact.

**What this repo does.** When a helper finishes, it builds a receipt from the
helper's real record: where it worked, which commands ran and how they ended,
what was blocked, which files changed. The receipt is attached to the
report, and if the report describes results but nothing was run, it says so:
those are predictions, not results.

**What we saw.** In one case the helper was not allowed to run anything, and
the receipt showed exactly that. In our small test Claude Haiku was already
careful and said "not verified" on its own; the receipt added the proof of
why.

**Who it is for.** People who use Claude Code with helper agents
(subagents) and want to know what was really done. It does not change what
the helpers do; it records it.

## For developers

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
