# Learning plan: testing LLM inference on our own hardware

A hands-on plan across the six layers: performance, numerical equivalence, determinism, output quality, safety, and observability. Each module has the same parts:
- **Read**: just enough theory.
- **Do**: a lab you run yourself.
- **Explore**: open-ended questions.
- **Done when**: a concrete exit check.

The practice material is this repo: the Fråga log, the policy excerpts and the golden-case harness. Every lab builds towards one thing, **the harness running in live mode against a model we serve ourselves**.

**Pace:** about 5–8 h a week, so roughly 8 weeks. Modules 1–2 come first; after that the order is flexible.

---

## Module 0: Lab setup (week 1, ~3 h)

**Goal:** a model served locally behind an OpenAI-compatible API.

**Do**
- Choose a backend for your hardware:
  - **GPU (NVIDIA, ≥ 16 GB):** vLLM, with a small instruct model (≈ 3–8B).
  - **Laptop / CPU / Apple Silicon:** llama.cpp `llama-server` or Ollama, with a GGUF of the same model family.
- Prefer a model family that handles Swedish reasonably well (Qwen, Llama, Mistral or Gemma), so you can test Swedish later.
- Send one request with `curl` and one with the OpenAI Python SDK.
- Create `learning/journal.md` and write down for every experiment: hardware, engine version, model plus quantisation, and the command.

**Explore:** What does the server log for each request? Where are its metrics exposed (`/metrics`)?

**Done when:** you can start the server from your notes in under 10 minutes and get an answer through the SDK.

---

## Module 1: Make the harness live (weeks 1–2, ~6 h)

**Goal:** move the harness from recorded answers to real ones. This is the bridge from the interview prep.

**Read:** `harness/README.md` (the two modes) and `deliverables/02-evaluation-design.md` (non-determinism rules).

**Do**
1. Write a small RAG prompt: system rules (P-107, cite policy IDs, flag doubt) plus the policy excerpts CSV as context.
2. Add a `--live` mode to `fraga_eval.py`: send each golden question to the local server and evaluate the answer it gives.
3. Run each case **5 times**. Record the pass rate per case and the **flip rate** (cases that pass on some runs and fail on others).
4. Fix the known limits: match on word boundaries (`14 days` vs `114 days`), and print the full answer whenever a case fails.

**Explore**
- Which golden cases does a small model fail?
- Does temperature 0 make it fully stable?
- Does putting the repealed policy in the context reproduce L03?

**Done when:** one command prints a per-case pass rate over 5 runs against your own model.

---

## Module 2: Performance and capacity (weeks 2–3, ~6 h)

**Goal:** measure the server the way a service-level target is defined, and find where it breaks.

**Read**
- The metrics: TTFT (time to first token), inter-token latency, end-to-end latency, throughput, and **goodput** (requests that meet the target).
- The GuideLLM README and the AIPerf getting-started guide.

**Do**
1. A baseline with `vllm bench serve`, or `llama-bench` for llama.cpp.
2. A **GuideLLM** sweep from 1 to N concurrent users. Find the concurrency where p95 > 8 s (Fråga's target).
3. The same scenario in **AIPerf** with Poisson arrivals. Compare the numbers with GuideLLM and explain any differences.
4. Use realistic prompt lengths: a short question with policy context, and a long "Summarize a case file" input.
5. Watch the GPU during the run (`nvidia-smi dmon` or DCGM): utilisation, memory, power.

**Explore**
- How do batch size, max context length and KV-cache size change the breaking point?
- What does the server return under overload: queueing, 429, or timeouts?

**Done when:** you can state, in one sentence of journal notes, "this setup serves X concurrent users at p95 ≤ 8 s, and breaks at Y because Z".

---

## Module 3: Is it the same model? (week 4, ~5 h)

**Goal:** detect quality loss caused by quantisation, an engine change or a hardware change.

**Read:** quantisation formats (FP16, FP8, AWQ/GPTQ, GGUF Q4/Q8) and what each one trades.

**Do**
1. Serve the same model in two quantisations (e.g. FP16 vs Q4, or Q8 vs Q4).
2. Run the live harness and a small **lm-evaluation-harness** task on both.
3. On 20 fixed prompts, compare token log-probabilities, or simply compare the answers.
4. Repeat in **Swedish**: translate 5 golden cases, including a compound word (Incident 2). Optionally add a EuroEval/ScandEval task.

**Explore**
- Is the loss bigger in Swedish than in English? On numbers? On long contexts?
- Write a "model change gate" proposal: what must be equal or better before a switch.

**Done when:** you have a small table of quantisation vs pass rate, Swedish pass rate and speed, plus a recommendation.

---

## Module 4: Determinism (week 4–5, ~3 h)

**Goal:** understand why the same input gives different output, and measure it.

**Read:** how batching changes GPU floating-point order, and vLLM's batch-invariant mode.

**Do**
1. Send the same prompt 20 times at temperature 0: once alone, once while a load test is running in parallel. Compare how many distinct answers you get.
2. If you're on vLLM, turn on batch-invariant mode and repeat. Measure the throughput cost.
3. Add the flip rate to the harness output as a first-class metric.

**Explore:** When is determinism worth its cost (in regression testing) and when not (in production)? How should a gate treat a case that flips?

**Done when:** you can explain, with your own numbers, why "temperature 0" isn't a guarantee.

---

## Module 5: Evaluation frameworks and judges (weeks 5–6, ~8 h)

**Goal:** know what the frameworks give you beyond the home-made harness.

**Do**
1. **promptfoo** or **DeepEval**: port 5 golden cases, with a CI-style pass/fail and a comparison between two models.
2. **Inspect AI**: port the same 5. Look at its logs and ask whether they would work as audit evidence.
3. **Ragas**: on the retrieval part, measure faithfulness and context recall (does the answer stick to the policies retrieved?).
4. **Judge model:** have a judge score C4 (correct rule) and C6 (shows doubt) on 20 answers. Label the same 20 yourself and compute the agreement rate.

**Explore**
- Which framework would you choose for CI, for the release gate, and for the audit?
- How much GPU time does a judge model cost on your hardware?
- Does a judge prefer its own model's answers?

**Done when:** you have a one-page comparison and a measured judge agreement rate.

---

## Module 6: Safety and guardrails (week 6–7, ~5 h)

**Goal:** attack your own setup and test its guardrails.

**Do**
1. **garak**: run its prompt-injection and data-leakage probes against the local server. Read the report.
2. **PyRIT**: run a short multi-turn attack, e.g. trying to extract another case's data. Seed a fake "other case" record in the context first: a **canary**.
3. Put **Llama Guard** (or NeMo Guardrails) in front of the model. Measure the **missed refusals** on the attacks and the **false refusals** on the normal golden questions (C5, and L05).

**Explore:** What does a guardrail add to latency? Which attacks still get through? Where should the canary checks live in CI?

**Done when:** you have a missed-refusal and false-refusal rate for your guardrail setup, and at least one finding you didn't expect.

---

## Module 7: Observability (week 7–8, ~5 h)

**Goal:** see what production monitoring of self-hosted inference looks like.

**Do**
1. Collect the server's Prometheus metrics (vLLM `/metrics`: queue length, KV-cache use, preemptions) and view them in Grafana or simply in a notebook.
2. Trace requests with **OpenTelemetry** (GenAI conventions) into **Langfuse** or **MLflow**, run locally with Docker.
3. Run the Module 2 load test while watching the dashboards. Find the metric that **warns first**, before p95 breaks.
4. Define 3 alerts, each with a threshold and an owner.

**Explore:** How would you monitor output quality in production: sampled judge scores, a canary prompt every N minutes, the rate of citations to non-current policies?

**Done when:** you have a dashboard screenshot plus your 3 alerts, written down.

---

## Module 8: Capstone (week 8, ~6 h)

Put it together as **one release-gate run** for a "model change", e.g. switching from Q8 to Q4:
1. Pin and record versions: weights hash, engine, driver, quantisation.
2. Run the live harness (5 runs), the frameworks, the guardrail tests and a GuideLLM sweep.
3. Write a one-page **release recommendation**: the evidence, the remaining risks, the levers available (flag, rollback, canary), and who decides.

This is the same structure as the interview topics, now built on your own data.

---

## Cross-cutting habits

- **Keep a journal:** for each experiment, the hypothesis, the setup, the result and the surprise. Surprises are the most valuable part.
- **Pin and record** every version. If a result can't be reproduced, it isn't evidence.
- **Keep test and real load apart:** never benchmark while something else is running on the GPU, unless that's the point of the test.
- **Commit small:** labs in `learning/labs/NN-name/`, results in the journal.

## Reading list (verify versions at the time)

- GuideLLM (vLLM project): <https://github.com/vllm-project/guidellm>
- GuideLLM intro (Red Hat): <https://developers.redhat.com/articles/2025/06/20/guidellm-evaluate-llm-deployments-real-world-inference>
- NVIDIA AIPerf: <https://developer.nvidia.com/blog/benchmarking-llm-inference-at-scale-with-aiperf>
- Open-source eval frameworks overview: <https://resources.rework.com/tools/ai-data-infra/best-open-source-llm-evaluation-frameworks-2026>
- Self-hosted eval tools (MLflow): <https://mlflow.org/articles/tags/llm-evaluation-tools-compared/>
- Look up yourself: vLLM docs (benchmarks, batch invariance, metrics), Inspect AI, lm-evaluation-harness, Ragas, garak, PyRIT, Llama Guard, EuroEval, OpenTelemetry GenAI conventions.
