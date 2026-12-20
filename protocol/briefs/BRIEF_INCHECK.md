# BRIEF_INCHECK: independent full-text decision (second or third reading)

You decide, from the full text, whether each study belongs in a systematic mapping of the records of runs
(execution provenance, traces, logs, audit records) of workflows, ML pipelines, and AI agent systems.
Another reader already decided each study; you are not told that decision, and you must not look for it
(do not open research/search/ft/out_ft*.tsv, extraction.tsv, overrides, or adjudication files).

Read first, in full: research/search/criteria.md (inclusion IC and exclusion EC criteria) and
research/extraction_form.md (definitions). Apply them exactly.

Input: incheck_todo_N.tsv with columns id, txt (path of the full text under research/search/).
Output: incheck_out_N.tsv, header `id	decision	criterion	reason	quote	where`:
- decision: in or ex. criterion: the IC that the study meets (in) or the EC that excludes it (ex).
- reason: one sentence specific to the study, naming its contribution about the record of runs or why it has none.
- quote: at most 25 words copied from the text that decide it; where: the section.

For each study read the abstract, the contribution list, the method or system section, and the evaluation.
Decide on what the study contributes and evaluates, never on keywords alone. A study whose record of runs is
only an input to another task (training, a classifier, a judge, a metric, recovery) without a contribution
about the record itself is EC3. Never fetch anything from the internet. No en dash or em dash characters.
Keep scripts under /tmp/<your batch name>/ and do not edit any other file.
