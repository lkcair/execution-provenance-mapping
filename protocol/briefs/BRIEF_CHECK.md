# Second-reader check of behavior values (systematic mapping, execution provenance)

Read first: research/search/criteria.md and
research/extraction_form.md (behaviors facet).

Input: one file rarecheck_todo_TAG_N.tsv (TAG is v3 or v4) (columns id, facet, value, system_type). Each row says that the first reader
recorded this behavior value for this included study. Full text: research/search/txt/<id>.txt (read it; do not fetch
anything).

For each row, find in the full text whether the RECORD the study proposes or evaluates holds that behavior of a run
(the behavior merely happening in the system, or being discussed, is not enough):
- handoff: the record captures a transfer of control, a task, or a conversation from one agent to another
  (delegation, handoff, agent-to-agent message that passes work). Agents only.
- memory: the record captures reads or writes of an agent's memory or of a shared memory or state store (what was
  stored or retrieved), as part of the run.
- loop_retry: the record captures iterations of a loop, retries of a failed step, or re-executions as such (with the
  iteration or retry identified), for agents or for workflow and pipeline tasks.
- check_approval: the record captures a check, validation, guard decision, or human or automated approval of a step
  or output, with its outcome.
- accountability: the record attributes each action or output to the agent, person, or organization responsible for it
  (who acted, on whose behalf, under which role or authorization), so that responsibility can be traced from the record.
- effect: the record captures external effects of the run on systems or the world outside it (writes to databases or
  files, transactions, sent messages or emails, API calls that change state, deployments), as effects.

Verdict: CORRECT (the text shows the record holds it), WRONG (it does not), BORDERLINE (only implied, or only the
system does it without the record holding it). Give a short verbatim quote (at most 30 words) and the section or page.
Judge every row by reading the study's method/approach and evaluation sections and the sections that describe the
record, not by keyword hits: a WRONG verdict needs that reading, not just the absence of a keyword (behaviors are named
in many ways). The system merely doing the behavior, without the record holding it, is BORDERLINE.

Output: append to research/search/rarecheck_out_TAG_N.tsv (same TAG and N), header
"id<TAB>facet<TAB>value<TAB>verdict<TAB>quote<TAB>where<TAB>note"; no tabs or newlines inside fields. Write as you go;
if the file already has rows, skip those (id, value) pairs. Cover every row. Edit no other file. Reply with counts per
value and verdict.

Never send any email address to any service. Do not use Unpaywall or any API that requires an email; use OpenAlex, Semantic Scholar, arXiv, and publisher or repository pages for open copies.
