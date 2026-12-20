# Second-reader check of rare-class values (systematic mapping, execution provenance)

Read first: research/search/criteria.md and
research/extraction_form.md.

Input: one file rarecheck_todo_TAG_N.tsv (columns id, facet, value). Each row says that the first reader recorded this
value for this included study. Full text: research/search/txt/<id>.txt (read it; do not fetch anything).

Decide whether the full text supports the value for the RECORD the study proposes or evaluates:
- behaviors routing: the record holds a routing decision among candidate agents (which agent was chosen, ideally among which).
- behaviors parallel: the record holds parallel branches of a run (concurrent steps and their join) as such.
- model prov_o: the record is modeled in W3C PROV (PROV-O or PROV-DM) or an extension of it.
- model ontology_other: the record is modeled in another ontology (not PROV), such as a domain OWL ontology.
- integrity_scope run / chain_of_runs: a digest, hash chain, or signature covers a whole run / links several runs.
- contribution integration: the main contribution integrates records of several systems, frameworks, or sources.
- reasoning rules_on_demand / labeling_index / materialized_closure: reachability or inference over the record is
  answered by rules evaluated at query time / a labeling or reachability index / a stored transitive closure.
- integration joint_query: one query runs over records from more than one source or system together.
- explanation_as_provenance yes: explanations computed from the record (attributions, counterfactuals, causal
  estimates) are stored back into the record as provenance.
- evaluation industrial: the study evaluates in an industrial setting (a company's real system or deployment).

Verdict: CORRECT, WRONG, or BORDERLINE (only implied, or only the system does it without the record holding it). Give a
short verbatim quote (at most 30 words) and the section. Judge by reading the method/approach, evaluation, and
record-describing sections, never from keyword hits; a WRONG verdict needs that reading.

Output: append to research/search/rarecheck_out_TAG_N.tsv (same TAG and N), header
"id<TAB>facet<TAB>value<TAB>verdict<TAB>quote<TAB>where<TAB>note"; no tabs or newlines inside fields. Write as you go;
skip rows already written. Cover every row. Edit no other file. Reply with counts per facet/value and verdict.

Never send any email address to any service. Do not use Unpaywall or any API that requires an email; use OpenAlex, Semantic Scholar, arXiv, and publisher or repository pages for open copies.
