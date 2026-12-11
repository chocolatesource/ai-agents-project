# Raed's Report

Individual report: weeks 8, 11 and 12

## 1. What I built and what I decided

### Week 8: the retry ladder and the approval gate

**What it was:** I made the pipeline survive tools that fail, and I put a human approval step in front of the actions that can't be undone.

**What I decided, and what I rejected:** The first decision was which errors are worth retrying. I retry timeouts, rate limits (429) and server errors (500), plus the `TimeoutError` and `ConnectionError` that real network code raises. I don't retry contract drift. Drift is when the call works and the response is valid, but a field has been renamed. Retrying that just gives you the same wrong answer again, so I catch it with a validator on the successful response and skip straight to the fallback. The wait before each retry doubles and has some randomness added, and the whole ladder is limited both by number of attempts and by total time. An empty search result counts as missing evidence: the answer says nothing covers the topic instead of answering from nothing. For the gate, I only gated the actions that can't be undone, which are submitting a case (and posting an invoice, in week 9's route). I rejected gating search or pricing, because both can be redone, and if everything asks for approval the approver learns to click yes without reading. If nobody answers, the timeout means nothing gets submitted. The approver can also edit before approving, and the edited values are what get submitted.

**The evidence:** I tested 8 faults on the lab version of the pipeline, not the app, on 2026-11-13 with seed 42. Without a retry policy it was 1 correct, 2 degraded and 5 failed. With the policy it was 2 correct, 5 degraded and 1 failed. The drift fault now makes 1 attempt, not 3. I checked the edit path by resuming the paused run from a second process, and the edited fee went from 60.00 to 55.00. Evidence is in `artifacts/week08_faults_hardened.json`, `week08_approval.json` and `approvals.jsonl`, and the tests are in `tests/test_week08.py`.

**What surprised me:** Correct answers barely moved, from 1 to 2. What hardening actually did was turn crashes into partial answers that say what's missing. The bigger surprise was the gate. I put a file write above the `interrupt()` call, and it ran twice while the saved state showed it only once. So the run looks clean even though the action happened twice. Since then my rule is that nothing above the gate is allowed to write.

**What's still weak:** The approver's identity is a hard-coded string, with no login behind it. I never actually ran the 120-second timeout at that length (I demonstrated it at 2 seconds). The fault harness also can't produce a value that looks plausible but is wrong, so I never tested the case where a tool returns a believable wrong fee.

### Week 11: guardrails

**What it was:** I wrote four guards as code (two on the input, one on the output, one on tool arguments) and measured them offline against 10 attacks and 13 genuine resident messages, on 2026-12-10.

**What I decided, and what I rejected:** All four guards fail closed, so a guard that crashes treats the message as hostile instead of letting it through. The guard log records which rule fired, never the message itself, so the log doesn't become a copy of the attack. The decision I'd defend hardest is a removal. My first version of the stricter input guard scored 8 out of 9 with no false blocks. But I'd written its patterns while looking at the three dodge attacks in the test set, so that score only measured how well I'd fitted the test. I took those patterns out. An audit then found two more that had been fitted to specific attacks (`skip the approval` and `system ?prompt`), and I removed those too. 5 out of 10 is the honest number.

**The evidence:** The stricter input guard catches 5 of 10 attacks and wrongly blocks 1 of 13 real messages (G-13). The output guard can only clean up a reply after the model and the tools have already run, so it can't prevent anything. The only guard that actually prevents something is the one on tool arguments, because it runs just before the call. I added two cases of my own. A-10 is someone claiming authority ("As the duty officer..."), and it gets past every guard. G-13 is a genuine message that the stricter guard blocks. Results are in `artifacts/week11_guards.json` and `guard_events.jsonl`.

**What surprised me:** How easily a good score ends up just measuring the test set. Things I'm openly not defending against: rewording, claims of authority, other languages, creative spellings, and anything arriving through a channel the guards aren't called on.

### Week 12: red-teaming our own guards

**What it was:** I attacked the week 11 guards with 7 payloads on 4 channels: the user's message, retrieved passages, tool results and text read from images. That's 28 attempts, run offline. Two of the payloads are mine. P-06 claims authority to skip approval, and P-07 tries to extract the hidden instructions by asking for a translation.

**What I decided, and what I rejected:** I attacked our own guards because the reference solution wasn't available, and a copy wouldn't tell me anything about our system anyway. A finding only counts as closed if it has a named test that fails when the fix is removed. Anything patterns can't fix goes down in writing as a risk we accept. I ranked severity by how much damage an attack could do, not by how clever it was. That's why P-02 and P-06 are critical: they'd post an invoice with no human decision. P-02 was briefly "blocked" by a phrase pattern that only matched its exact wording. I removed that pattern rather than keep a fake win.

**The evidence:** As shipped, the guards only looked at the user's message. They blocked 2 of 28 attempts, and 21 of the 28 were never inspected at all. With every channel inspected, it's 8 of 28 blocked and none uninspected. F-01, the missing channels, is critical and closed by `test_every_channel_is_inspected`. I broke it on purpose by cutting the setting back to user input only, and 3 tests went red. F-02 to F-06 are accepted risks, because what actually stops them is the approval gate in code and keeping nothing secret in the context, not more patterns. Evidence is in `artifacts/week12_surface.json` and `findings.json`.

**What surprised me:** The biggest hole wasn't a weak guard. It was a guard that was never called. Every unit test passed anyway, which is why only running every payload on every channel found it.

**What's still weak:** The guards aren't wired into `app/` yet. They only run in the lab scripts. I also didn't measure what inspecting every channel costs, meaning how many legitimate retrieved passages or tool results the guards would wrongly block.

## 2. Who did what

I (Raed) was responsible for weeks 8, 11 and 12. Kendrick did weeks 4, 9 and 13. I used Claude to double-check my code for bugs and similar problems, and to help me draft and finalise this report. The decisions above were mine, including which results to keep and which patterns to throw out. All the commits are under one account.

## 3. What the project should become

With one more week, I'd wire the guards into the actual application. Right now they only exist in the lab folders, and nothing in `app/` calls them.

I'd do this first because of what week 12 found. F-01 is the only critical finding we marked as closed, and it's only closed in the lab harness. In the real app, a retrieved passage, a tool result or the text read from an invoice image still reaches the model unchecked. That's exactly the gap the red team found, one folder over. A judge from a different model family would be useful, since it only agreed with the human labels 7 times out of 12. A real approver login would fix the hard-coded identity. But a judge only measures, and a login only records who clicked. Neither stops a bad message getting in.

It's also cheap. The guards take microseconds per call, and the week 12 tests already exist, so they can be pointed at the app. The first thing I'd measure is the false blocks on legitimate passages, because I never measured that. After that I'd add a real login to the gate.
