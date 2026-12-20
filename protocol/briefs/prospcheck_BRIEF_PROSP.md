# Check of the prospective provenance value "stored" against the full text (systematic mapping, 16/12/2026)

Each input row (research/search/prospcheck/todo_N.tsv: id, prospective, prospective_elements) says that a reader coded
the study as keeping prospective provenance "stored". Read the full text research/search/txt/<id>.txt (record-describing,
method, and implementation sections; never decide from keyword hits; fetch nothing) and decide the value again:
- stored: the record that the study proposes or evaluates holds or links, as part of the provenance record, the
  specification that was executed: the workflow or pipeline definition, the script or code version captured with the
  run, the agent graph, plan, or task decomposition, the agent definitions (roles, system prompts, instructions), the
  prompt templates, the tool definitions or schemas, or the model and configuration files. Freire et al. (2008):
  prospective provenance is the specification of the steps that must be followed to generate a data product.
- identified: the record names the specification only by an identifier, a version, a path, or a content hash, without
  holding it.
- none: the record holds only what happened in the execution (calls, outputs, plan steps as executed, intentions as
  executed). A plan or a configuration that exists only outside the record (in a repository, in the system) is none.
Output: append to research/search/prospcheck/out_N.tsv, header
"id<TAB>first<TAB>value<TAB>elements<TAB>quote<TAB>where<TAB>note" where value is stored, identified, or none,
elements are the elements kept or identified (workflow_definition, pipeline_definition, code, agent_plan,
agent_definition, prompt, tool_schema, model_config, environment, joined by |, empty for none), quote at most 30 words
copied from the text that decides it. Write as you go; skip ids already written; cover every row; no tabs or newlines
inside fields; no en or em dashes. Edit no other file. Reply with counts per value.
