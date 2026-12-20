# BRIEF_ARITY: single-agent or multi-agent (referee v3, item 6)

Goal: for each agent study of the map, say whether the system whose runs the record holds has one agent or more than one.

Input: a batch file `research/search/arity/aNN.tsv` with columns id, title. Full text in `research/search/txt/<id>.txt`.

For each id, read the abstract, the system or architecture section, and the evaluation section of the full text, then
write one row to `research/search/arity/out_aNN.tsv` (tab separated, header `id	arity	evidence`):

- `multi`: the recorded runs involve two or more agents that pass work, messages, or control to each other
  (orchestrator and workers, planner and executor as separate agents, crews, agent-to-agent protocol calls, handoffs),
  or the study's record model is stated to cover such systems and is evaluated on at least one.
- `single`: the recorded runs involve one agent (one LLM loop with tools, even if it calls many tools or sub-prompts),
  and the study never records interaction between agents.
- `generic`: the record model is stated for agents in general and the evaluation does not show which (for example,
  a schema or ledger with no run, or runs whose agent count is not stated).

Rules:
- A tool, an MCP server, a retriever, or a judge model is not an agent. Several prompts inside one loop are one agent.
- Several independent agents evaluated one at a time, never interacting, are `single`.
- `evidence`: one short phrase from the paper (at most 20 words, quoted as written) that decides the value, plus the
  section. No en dash or em dash characters.
- Do not change any other file. Keep scripts under /tmp/<your batch name>/.
- Decisive rule for designs never run: if the study reports no run of the system (only a design, a scenario, a
  specification, formal proofs, or results quoted from another paper), the value is `generic`, even when the design
  is explicitly multi-agent. `multi` needs at least one reported run in which two or more agents interact.
