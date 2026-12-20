# BRIEF_NOTEXT: classify studies without a legal full text from title and abstract (referee v3, item 5)

These candidates reached full-text screening but no legal full text could be obtained, so the map excludes them (EC6).
To see whether their loss could change the comparison between kinds of system (MQ7), classify each one from its
title and abstract only. Read research/search/criteria.md and research/extraction_form.md first.

Input: batches/notext_N.tsv (id, title, year, venue, abstract). Output: notext_out_N.tsv, tab separated, header
`id	likely	system	prov	lineage	graph	integrity	reproducibility	audit	note`:
- likely: in (the title and abstract show a contribution about the record of runs of workflows, ML pipelines, or AI
  agents, as the criteria require), out (they show it would be excluded), or unclear (no abstract, or not enough).
- system: agent, workflow, ml_pipeline, other, or unclear (the kind of system whose runs the record holds).
- prov, lineage, graph, integrity, reproducibility, audit: yes when the title or abstract states it (W3C PROV used or
  exported; lineage between outputs and inputs recorded; graph database or triple store; hashes, chains, signatures,
  or Merkle structures protecting the record; record used for reproducibility; record used for audit), else no.
- note: at most 12 words. No en or em dashes. Decide each record on its own; never by position or default.
Keep scripts under /tmp/<your batch name>/ on both machines. Edit no other file. Never fetch anything.
