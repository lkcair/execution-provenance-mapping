# Extraction form (one row per included study, file research/search/extraction.tsv)

Columns and allowed values. Multi-valued cells use `|`. Every value is checked against the full text; `evidence`
holds the page or section that supports each non-obvious value.

| column | values | definition |
|---|---|---|
| id | candidate id | from candidates.tsv |
| year | yyyy | first public version |
| venue | name | published venue, or `arXiv` |
| venue_type | journal, conference, workshop, preprint, grey | grey = docs, specs, white papers, theses |
| community | SE, DB, SW, AI, Sec, HCI, other | field of the venue (SW = Semantic Web, Sec = security) |
| research_type | evaluation, validation, solution, philosophical, opinion, experience | Wieringa et al. as used by Petersen et al. 2015 |
| system_type | agent, workflow, ml_pipeline | whose execution the record holds (IC1, version 2) |
| contribution | model, capture, integration, store_query, audit_attribution, benchmark, tool, guideline | main contribution(s) |
| behaviors | calls, routing, handoff, parallel, memory, loop_retry, check_approval, effect, lineage, accountability, failure | behaviors of a run the record holds (MQ2); for workflows and ML pipelines, calls are task or activity executions, and routing and handoff apply only to agents |
| capture | spans, native_events, gateway, capture_library, declared, logs_post_hoc, protocol_messages | path of the record (MQ3) |
| model | prov_o, prov_export, ontology_other, own_schema, otel_only | data model (MQ3) |
| frameworks | names | agent frameworks, protocols, workflow systems, or ML tracking tools read; `none` |
| integration | single, several, joint_query | one source, many sources, one query over many (MQ4) |
| storage | files, relational, document, graph_db, triple_store, stream, distributed, none | where records live (MQ4) |
| reasoning | none, materialized_closure, rules_on_demand, recursive_query, labeling_index | how reachability or inference is answered (MQ4) |
| integrity | none, hash_chain, signature, merkle, content_addressing | tamper evidence or identity (MQ4) |
| config_identity | none, names_only, versions, content_hash | how the configuration that ran (model, prompts, tools, settings) is identified (MQ2) |
| integrity_scope | none, call, event, record, run, chain_of_runs | what a digest, chain, or signature covers (MQ4) |
| purpose | observability, debugging, failure_attribution, audit, accountability, reproducibility, compliance, security | uses of the record (MQ5) |
| timing | post_hoc, online, both | whether the record is read after the run or during it (MQ5) |
| explanation | none, attribution, shapley, counterfactual, causal_estimate | explanations computed from the record (MQ5) |
| explanation_as_provenance | yes, no | whether those explanations are stored back as provenance (MQ5) |
| evaluation | none, example, case_study, benchmark, experiment, industrial | strongest evaluation (MQ6) |
| eval_scale | free text | runs, systems, frameworks, traces |
| artifact | yes, no | code or data available |
| qa1 to qa5 | 1, 0.5, 0 | quality questions QA1 to QA5 of the Research Method |
| notes | free text | limits the authors state, future work |
