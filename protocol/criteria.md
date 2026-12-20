# Selection criteria (title and abstract screening, then full text)

Topic (version 2, 02/11/2026, author: map the existing provenance work too, such as workflow provenance): execution
provenance of computational systems, from scientific and data workflows and ML pipelines to multi-agent AI and LLM agent
systems: how their runs are recorded, modeled, integrated, stored and queried, and used for observability,
auditability, accountability, failure attribution, reproducibility, and compliance. Version 1 (agents only) is kept in
criteria_v1_agents_only.md.

## Inclusion (all of IC1 to IC4)
- **IC1 (system)**: the study records the execution of (a) LLM agents, LLM-based multi-agent systems, agentic AI
  systems/workflows, or (pre-LLM) multi-agent AI systems; (b) scientific, data, or business workflows and pipelines run
  by a workflow management system, a script, or a notebook; or (c) machine learning pipelines and model lifecycles
  (training, evaluation, deployment runs). The facet system_type records which (agent, workflow, ml_pipeline).
- **IC2 (contribution)**: it proposes or evaluates at least one of: a provenance, lineage, trace, or execution-record
  model or ontology (W3C PROV/PROV-O extension, other ontology, own schema); capture or instrumentation of agent runs
  (OpenTelemetry spans, framework callbacks or native events, gateways or proxies, capture libraries, protocol
  messages); integration of records across frameworks or sources; storage or query of such records (graph stores,
  closures, distributed stores); or a use of such records for observability, auditing, accountability, failure
  attribution or root-cause analysis, reproducibility or replay, or regulatory compliance (for example the EU AI Act).
  A benchmark or dataset counts when its object is the execution record (for example traces built for failure
  attribution or telemetry sufficiency).
- **IC3 (type)**: primary study (solution, validation, evaluation, experience, or a position paper that proposes a
  concrete record model or architecture).
- **IC4 (time, language, access)**: first public version 2020 to 2026; English (Portuguese accepted for Brazilian
  venues: SBBD, SBES, SBSC, JIDM, JSERD, BRACIS, ONTOBRAS); full text obtainable (open access, arXiv, or the
  author's prior corpus).

## Exclusion (any)
- **EC1 (no executed system)**: no recorded execution of a computational system in scope (for example database
  query provenance such as why- or how-provenance, provenance of documents, media, or data sources only, C2PA,
  software supply-chain bills of materials, LLM output attribution to training data or retrieved context).
- **EC2 (static metadata only)**: describes datasets, models, or artifacts with static metadata (model cards,
  datasheets, catalogs, AIBOM) and records no run that produced or used them.
- **EC3 (no record)**: the study uses execution traces, logs, or provenance only as input to something else (for example training on
  trajectories, agent memory, RAG citation, prompt-injection defence that never records or models the run) and
  contributes nothing about the record, its model, capture, integration, storage, query, or audit use.
  Security defences that build and query a provenance or information-flow graph of the agent run are kept (IC2).
- **EC4 (other sense)**: "agent", "trace", "lineage", or "provenance" in another sense (chemical or biological agents,
  cell or viral lineage, contact tracing, ray tracing, software requirements traceability, network telemetry, OS
  intrusion-detection provenance graphs of operating systems, MARL policy training, robotics control, provenance of
  physical goods, food, or art).
- **EC5 (secondary)**: survey, systematic review, or mapping study. Kept in `secondary.tsv` as related surveys.
- **EC6 (form)**: not English or Portuguese; outside 2020 to 2026; no full text; abstract-only, editorial, tutorial,
  poster abstract under 2 pages, thesis proposal without results, product documentation (grey sources about agent
  frameworks are kept separately in the prior corpus and are not studies).
- **EC7 (duplicate)**: the same study in another version (arXiv and venue): the venue version is kept, the arXiv id is
  recorded in the same row.

## Procedure
1. Automatic pre-filter (`scripts/screen_auto.py`, rules logged per record with code `ex-auto-*`): year outside
   2020-2026; no intervention term (provenance, lineage, audit, trace/tracing/trajectory, log, observability,
   telemetry, accountability, attribution, root cause, forensic, reproducibility, replay, compliance, traceability,
   tamper, ontology, knowledge/event graph, runtime monitoring) in title+abstract; no agent term (agent, agentic,
   multi-agent); non-LLM agent records whose title has no record/audit/provenance focus. Records without abstract are
   judged on the title by the same rules and go to manual screening when the title matches.
2. Manual title-and-abstract screening of everything left, with one decision (`in`, `in?` for unsure-keep, `ex`) and a
   one-line reason with the criterion code. Unsure records go to full text.
3. Full-text check of every `in`/`in?`: confirm IC1-IC4, then extract (extraction form).

## Version 3 (20/11/2026): refinement of the included set (author: "1300+ is too big ... needs to filter better")

Applied to every study that version 2 included (1,324), after full-text screening and extraction, as a third
selection stage. Sources: Felizardo, Nakagawa, Fabbri and Ferrari (2017), Revisao Sistematica da Literatura em
Engenharia de Software, Cap. 4 Q1 and Q3 (criteria aligned with the goal; quality indexes may exclude studies when
the protocol says so) and Cap. 6 Q7 and Q9 (mapping studies decide in planning whether quality excludes studies).

- **IC2 (version 3, focus)**: the execution record itself is the main object of the contribution: the study proposes
  or evaluates how the record of a run is modeled, captured, integrated, stored or queried, or protected. A use of
  records (audit, attribution, reproducibility, compliance) counts only when the study contributes one of these for
  the record it uses.
- **EC8 (record as input)**: the study uses execution records only as input to another task (failure attribution,
  anomaly or attack detection, debugging, runtime verification, evaluation or benchmarking of agents, explanation,
  visual analysis) and contributes no model, capture, integration, storage, query, or integrity mechanism for them.
  Replaces the version-2 exception that kept security defences building a graph of the run.
- **EC9 (record as one feature)**: the record is one component of a broader system, platform, governance or
  authorization framework, agent runtime, or domain application whose contribution lies elsewhere.
- **EC10 (quality)**: quality score below 3 of 5 (QA1 to QA5, 1 / 0.5 / 0), i.e. the study meets fewer than three
  quality criteria.
- **EC11 (source)**: neither published in a peer-reviewed venue nor posted on a moderated preprint server (arXiv,
  bioRxiv, medRxiv, SSRN, Research Square, OSF, TechRxiv, ChemRxiv): self-archived deposits (Zenodo), white papers,
  technical reports, drafts, and theses.

Procedure: one reader (the coordinating agent, Claude Opus 5.5) read the title, abstract, contribution facet, and the
full-text reader's reason of each of the 1,324 studies and applied IC2 v3, EC8, and EC9 (research/search/refine_v3.tsv,
one reason per exclusion). EC10 and EC11 are computed by tools/genresults.py from the extraction data, in that order.

## Version 3.1 (24/11/2026): scope matching the main research question (author chose "Match the RQ")
Main RQ of the dissertation: how can the execution provenance of multi-agent AI systems built on different agent
frameworks be integrated so that their runs can be observed, audited, and explained?
- **IC2 (3.1)**: the study contributes to the execution record (model, capture, integration, storage or query,
  integrity) **or** observes, audits, or explains runs from their execution records (observability tools and trace
  viewers, monitors, audits and conformance or compliance checks, runtime verification, failure attribution, root-cause
  diagnosis, explanations of runs, benchmarks of these methods).
- **EC8 (3.1)**: uses records only for another task: security detection or defence (prompt injection, poisoning,
  intrusion, anomaly detection), capability or evaluation benchmarks and harness testing, training data, cost, energy,
  or performance profiling, behavioural fingerprinting, watermarking.
- EC9, EC10, EC11 unchanged. research/search/refine_v31.tsv lists the 207 re-admitted studies (205 EC8, 2 EC9:
  C15791 KYA and C07842 ORNL Flowcept deployment, integration across frameworks); genresults applies it over
  refine_v3.tsv, then the EC10 and EC11 gates.

## Version 3.2 (24/11/2026): the workflow and ML baseline keeps only what agent runs could reuse
author, asked "but are they relevant bro??" about notebook and script studies, chose "Keep only reusable parts".
- **EC12 (workflow and ML studies only)**: the study is tied to one scientific domain, one tool, or notebook use
  (usability, re-execution, state capture) and contributes no general model or ontology, no integration or joint
  query across systems, no storage or query technique, no integrity mechanism, and no audit or explanation method.
  research/search/refine_v32.tsv lists the 110 exclusions; genresults applies it after refine_v31.tsv.
