# Title and abstract screening (systematic mapping, execution provenance of multi-agent AI systems)

Read first, in full: research/search/criteria.md (IC1 to IC4, EC1 to EC7).

Your input is one batch file bN.tsv (columns: id, title, year, venue, venue_type, abstract, sources, prior_file).
For EACH row, read the title and the whole abstract and decide:
- in: the study plausibly meets IC1 to IC4 (criteria version 2: the recorded execution of an LLM agent / agentic /
  multi-agent AI system, OR of a scientific, data, or business workflow or pipeline run by a workflow system, a script,
  or a notebook, OR of a machine learning pipeline or model lifecycle; and a contribution about the record of that
  execution: a provenance, lineage, trace, log, or audit-trail model; its capture or
  instrumentation; its integration, storage, or query; an audit, accountability, failure-attribution, or
  root-cause method over runs; a benchmark or dataset of execution records; or a tool for them).
- unsure: the abstract does not let you decide (for example the record may be a side contribution, or it is unclear
  whether a run is recorded at all). Unsure goes to full text, so use it whenever in doubt.
- ex with the FIRST failing criterion (EC1 to EC7) and a one-line reason. Use EC3 only when the abstract shows that the
  traces or logs are merely input to another task (training, a judge, a monitor's classifier, a benchmark score)
  with no contribution about the record or an audit/attribution over it. Never use EC3 as a default.
Rows without an abstract are judged on the title; if the title is compatible with the criteria, mark unsure.

Output: write research/search/screened_bN.tsv with header
"id<TAB>decision<TAB>criterion<TAB>reason" (decision in, unsure, or ex; criterion empty for in/unsure), one line per
row, appending as you go so work survives interruptions; if the file already has rows, skip those ids. Cover EVERY
row of the batch. Edit no other file. Reply with counts (in, unsure, ex by criterion).

Never send any email address to any service. Do not use Unpaywall or any API that requires an email; use OpenAlex, Semantic Scholar, arXiv, and publisher or repository pages for open copies.
