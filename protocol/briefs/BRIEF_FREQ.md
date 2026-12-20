# Second-reader precision sample of frequent classes (systematic mapping, execution provenance)

Read first: research/search/criteria.md and
research/extraction_form.md.

Input: one file freqcheck_todo_N.tsv (columns id, facet, value). Each row says that the first reader recorded this
value of this facet for this included study. Full text: research/search/txt/<id>.txt (read it; do not fetch anything).

For each row, decide whether the full text supports the value for the record (log, trace, provenance, audit trail)
that the study proposes or evaluates:
- behaviors calls: the record holds model calls, tool calls, or, for workflows and pipelines, task or activity executions.
- behaviors lineage: the record links outputs to the inputs or earlier outputs they were derived from.
- behaviors failure: the record holds failures, errors, or exceptions of the run as such.
- capture logs_post_hoc: the record is built by reading logs or traces after the run.
- capture declared: the application or the developer declares the record explicitly (API calls, annotations, decorators).
- capture native_events: the record is built from the framework's or workflow system's own callbacks, hooks, or events.
- capture capture_library: a library or agent instruments the run (wrapping, monkey-patching, tracing agent).
- model own_schema: the record uses a schema the authors define (not PROV, not another ontology, not plain OpenTelemetry).
- storage files / relational: the record is kept in files (JSON, logs, Parquet, etc.) / in a relational database.
- purpose audit / reproducibility / debugging: the study uses or motivates the record for that purpose explicitly.
- integrity content_addressing / hash_chain / signature: the record is protected or identified by content hashes /
  a chain of hashes linking entries / digital signatures.

Verdict: CORRECT, WRONG, or BORDERLINE (only implied). Give a short verbatim quote (at most 30 words) and the section.
Judge every row by reading the method/approach, evaluation, and record-describing sections, never from keyword hits;
a WRONG verdict needs that reading.

Output: append to research/search/freqcheck_out_N.tsv (same N), header
"id<TAB>facet<TAB>value<TAB>verdict<TAB>quote<TAB>where<TAB>note"; no tabs or newlines inside fields. Write as you go;
skip (id, facet, value) rows already written. Cover every row. Edit no other file. Reply with counts per value and verdict.

Never send any email address to any service. Do not use Unpaywall or any API that requires an email; use OpenAlex, Semantic Scholar, arXiv, and publisher or repository pages for open copies.
