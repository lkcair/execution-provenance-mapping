POP_AGENT = ['"LLM agent"', '"LLM agents"', '"LLM-based agent"', '"LLM-based agents"', '"language model agent"',
             '"language model agents"', '"AI agent"', '"AI agents"', 'agentic', '"multi-agent"', 'multiagent',
             '"autonomous agent"', '"autonomous agents"', '"agent workflow"', '"agent workflows"']
POP_LLM_AGENT = ['"LLM agent"', '"LLM agents"', '"LLM-based agent"', '"LLM-based agents"', '"AI agent"', '"AI agents"',
                 'agentic', '"LLM multi-agent"', '"multi-agent LLM"', '"LLM-based multi-agent"', '"LLM application"',
                 '"LLM applications"', '"compound AI"', '"foundation model-based agent"', '"foundation model-based agents"',
                 '"foundation model based agents"', '"agent framework"', '"agent frameworks"', '"agentic systems"']
POP_AI = ['"machine learning"', '"deep learning"', '"artificial intelligence"', '"AI system"', '"AI systems"', 'LLM',
          'LLMs', '"large language model"', '"large language models"', 'agent', 'agents', 'agentic']

STRINGS = {
    'S1': {
        'name': 'Provenance and lineage of agent systems',
        'I': ['provenance', '"data lineage"', '"lineage tracking"', '"audit trail"', '"audit trails"', '"audit log"',
              '"audit logs"'],
        'P': POP_AGENT,
        'dblp_I': r'provenance|lineage|audit trail|audit log',
        'dblp_P': r'agent|multiagent',
        'plain': ['provenance LLM agents', 'provenance multi-agent systems', 'provenance agentic workflows',
                  'audit trail AI agents', 'data lineage LLM agents'],
    },
    'S2': {
        'name': 'Observability and tracing of LLM agent systems',
        'I': ['observability', 'observable', 'OpenTelemetry', 'tracing', 'telemetry', '"execution trace"', '"execution traces"',
              'AgentOps', 'LLMOps'],
        'P': POP_LLM_AGENT,
        'dblp_I': r'observab|opentelemetry|tracing|telemetry|execution trace|(^|[^a-z])traces?([^a-z]|$)|logging',
        'dblp_P': r'agentic|(^|[^a-z])llms?([^a-z]|$)|language model|ai agent|llm agent|compound ai|multi-agent',
        'plain': ['observability LLM agents', 'OpenTelemetry LLM agent tracing', 'tracing agentic AI systems',
                  'telemetry multi-agent LLM', 'execution traces LLM agents'],
    },
    'S3': {
        'name': 'PROV-based and ontology models for AI and agents',
        'I': ['"W3C PROV"', '"PROV-O"', '"PROV-DM"', '"PROV ontology"', '"provenance ontology"',
              '"provenance model"', '"provenance models"'],
        'P': POP_AI,
        'dblp_I': r'prov-o|w3c prov|prov-dm|(^|[^a-z])prov([^a-z]|$)|provenance ontolog|provenance model|ontology .*provenance',
        'dblp_P': r'machine learning|artificial intelligence|(^|[^a-z])ai([^a-z]|$)|(^|[^a-z])llms?([^a-z]|$)|language model|agent|deep learning',
        'plain': ['W3C PROV machine learning provenance', 'PROV-O ontology AI systems', 'provenance ontology LLM agents',
                  'PROV-DM extension artificial intelligence'],
    },
    'S4': {
        'name': 'Accountability, failure attribution and compliance of LLM agent systems',
        'I': ['accountability', 'auditability', '"failure attribution"', '"root cause"', 'reproducibility',
              '"AI Act"', 'traceability'],
        'P': POP_LLM_AGENT,
        'dblp_I': r'accountab|auditab|(^|[^a-z])audit|failure attribution|blame|root cause|reproducib|ai act|traceab|forensic',
        'dblp_P': r'agentic|ai agents?|llm agents?|llm-based (multi-)?agents?|multi-agent llm|llm multi-agent|language model agents?|agent systems?',
        'plain': ['failure attribution LLM multi-agent systems', 'accountability AI agents audit',
                  'auditability agentic AI', 'EU AI Act AI agents traceability', 'reproducibility LLM agents'],
    },
    'S5': {
        'name': 'Provenance capture, storage and query for AI workflows',
        'I': ['"provenance capture"', '"provenance graph"', '"provenance graphs"', '"provenance query"',
              '"provenance queries"', '"provenance store"', '"provenance tracking"', '"workflow provenance"',
              '"provenance system"', '"provenance management"'],
        'P': POP_AI,
        'dblp_I': r'provenance (capture|graph|quer|stor|track|system|manag|collect)|workflow provenance|provenance-aware|provenance data',
        'dblp_P': r'machine learning|deep learning|artificial intelligence|(^|[^a-z])ai([^a-z]|$)|(^|[^a-z])llms?([^a-z]|$)|language model|agent',
        'plain': ['provenance capture machine learning workflows', 'provenance graph query AI workflows',
                  'provenance tracking LLM', 'workflow provenance AI agents'],
    },
    'S6': {
        'name': 'Semantic models and runtime monitoring of agentic systems (added in iteration 2)',
        'I': ['ontology', 'ontologies', 'OWL', 'RDF', '"knowledge graph"', '"event graph"', '"event graphs"',
              '"runtime monitoring"', '"runtime enforcement"', '"runtime verification"'],
        'P': ['"agentic AI"', '"agentic systems"', '"agentic workflow"', '"agentic workflows"', '"LLM agent"',
              '"LLM agents"', '"AI agents"', '"LLM-based multi-agent"', '"LLM multi-agent"',
              '"foundation model-based agents"'],
        'dblp_I': r'ontolog|(^|[^a-z])owl([^a-z]|$)|(^|[^a-z])rdf([^a-z]|$)|knowledge graph|event graph|runtime (monitor|enforce|verif)|policy enforcement',
        'dblp_P': r'agentic|ai agents?|llm agents?|llm-based (multi-)?agents?|llm multi-agent|foundation model',
        'plain': ['ontology agentic AI systems', 'runtime monitoring LLM agents event graph',
                  'knowledge graph of agent workflows audit'],
    },
}


def boolean(s, op_or=' OR ', op_and=' AND '):
    groups = ([STRINGS[s]['R']] if STRINGS[s].get('R') else []) + [STRINGS[s]['I'], STRINGS[s]['P']]
    return op_and.join('(' + op_or.join(g) + ')' for g in groups)

I_PROV = ['provenance', '"data lineage"', '"workflow lineage"', '"lineage tracking"', '"lineage capture"']

STRINGS_WF = {
    'S7': {
        'name': 'Provenance of workflows, data pipelines, scripts, and notebooks (version 2)',
        'I': I_PROV,
        'P': ['workflow', 'workflows', '"workflow management system"', '"workflow system"', '"data pipeline"',
              '"data pipelines"', 'notebook', 'notebooks', '"python script"', '"python scripts"'],
        'dblp_I': r'provenance|data lineage|workflow lineage|lineage (tracking|capture)',
        'dblp_P': r'workflow|pipeline|notebook|script',
        'plain': ['workflow provenance capture', 'provenance scientific workflows', 'provenance data pipelines',
                  'provenance notebooks scripts', 'workflow provenance query'],
    },
    'S8': {
        'name': 'Provenance of machine learning pipelines and lifecycles (version 2)',
        'I': I_PROV,
        'P': ['"machine learning"', '"deep learning"', 'MLOps', '"ML pipeline"', '"ML pipelines"', '"model training"',
              '"experiment tracking"'],
        'dblp_I': r'provenance|data lineage|lineage (tracking|capture)',
        'dblp_P': r'machine learning|deep learning|mlops|(^|[^a-z])ml([^a-z]|$)|model training|experiment',
        'plain': ['provenance machine learning pipelines', 'ML lifecycle provenance', 'MLOps provenance lineage',
                  'experiment tracking provenance deep learning'],
    },
}

STRINGS_WF2 = {
    'S9': {
        'name': 'Provenance of notebooks, containers, HPC runs, simulations, and neural network training (version 3)',
        'I': I_PROV,
        'P': ['Jupyter', 'container', 'containers', 'HPC', '"high-performance computing"', 'simulation', 'simulations',
              '"neural network"', '"neural networks"', 'hyperparameter', 'hyperparameters', 'execution', 'executions',
              '"statistical software"', '"research software"', '"computational experiment"',
              '"computational experiments"'],
        'dblp_I': r'provenance|data lineage|lineage (tracking|capture)',
        'dblp_P': r'jupyter|container|hpc|high.performance|simulation|neural network|hyperparameter|execution|statistical|research software|computational experiment',
        'plain': ['provenance Jupyter notebooks', 'provenance container runtimes', 'provenance HPC simulations',
                  'provenance neural network training hyperparameters', 'provenance reproduced executions',
                  'provenance statistical analysis software'],
    },
}

# Round 4 (24/11/2026, rule M9): the main research question asks how records are integrated, observed, audited,
# and explained, and strings S1 to S9 hold no explanation terms and no integration terms. Each round-4 string has
# three groups: record terms (R) AND concept terms (I) AND population terms (P).
R_RECORD = ['provenance', 'lineage', 'trace', 'traces', 'tracing', 'trajectory', 'trajectories', 'telemetry',
            'observability', '"audit trail"', '"audit trails"', '"execution log"', '"execution logs"']
P_ALL = ['"LLM agent"', '"LLM agents"', '"AI agent"', '"AI agents"', 'agentic', '"multi-agent"', 'multiagent',
         'workflow', 'workflows', '"machine learning pipeline"', '"ML pipeline"', '"data pipeline"']
STRINGS_R4 = {
    'S10': {
        'name': 'Explanation of runs from their records (round 4)',
        'R': R_RECORD,
        'I': ['explainability', 'explanation', 'explanations', 'explainable', 'counterfactual', 'Shapley', '"why-not"',
              '"causal attribution"', '"failure attribution"', '"error attribution"', '"root cause"'],
        'P': P_ALL,
        'dblp_R': r'provenan|lineage|trace|tracing|trajector|telemetry|observab|audit trail|execution log',
        'dblp_I': r'explain|explanation|counterfactual|shapley|why-not|attribution|root cause',
        'dblp_P': r'agent|agentic|multi-agent|workflow|pipeline',
        'plain': ['explaining LLM agent runs from execution traces', 'counterfactual explanation agent trajectories',
                  'Shapley attribution multi-agent provenance', 'why-not provenance workflow', 'failure attribution multi-agent traces',
                  'provenance-based explanation machine learning pipeline'],
    },
    'S11': {
        'name': 'Integration of records across frameworks (round 4)',
        'R': R_RECORD,
        'I': ['integration', 'interoperability', 'interoperable', '"cross-framework"', '"framework-agnostic"',
              '"framework-independent"', 'heterogeneous', '"unified schema"', '"common vocabulary"',
              '"semantic conventions"', 'adapter', 'adapters'],
        'P': ['"LLM agent"', '"LLM agents"', '"AI agent"', '"AI agents"', 'agentic', '"multi-agent"', 'multiagent',
              '"agent framework"', '"agent frameworks"', '"Model Context Protocol"', 'Agent2Agent'],
        'dblp_R': r'provenan|lineage|trace|tracing|trajector|telemetry|observab|audit trail|execution log',
        'dblp_I': r'integrat|interoperab|cross-framework|framework-agnostic|heterogen|unified|common vocabulary|semantic convention|adapter',
        'dblp_P': r'agent|agentic|multi-agent|model context protocol|agent2agent',
        'plain': ['integrating traces across agent frameworks', 'interoperable provenance multi-agent systems',
                  'framework-agnostic observability LLM agents', 'unified schema agent execution traces',
                  'heterogeneous agent runtimes telemetry integration', 'OpenTelemetry semantic conventions agents'],
    },
}

# Round 5 (24/11/2026, author: "execution is missing from search terms??? since main is execution provenance??"):
# the record named as the execution of a run, without provenance, trace, telemetry, or audit terms. Two groups,
# execution-record phrases (I) AND the populations of round 4 (P).
I_EXEC = ['"execution provenance"', '"execution record"', '"execution records"', '"execution history"',
          '"execution histories"', '"execution log"', '"execution logs"', '"execution trace"', '"execution traces"',
          '"execution data"', '"execution graph"', '"execution graphs"', '"execution metadata"', '"run provenance"',
          '"runtime provenance"', '"run history"', '"run logs"', '"agent execution"', '"agent executions"']
STRINGS_R5 = {
    'S12': {
        'name': 'Execution records of runs (round 5)',
        'I': I_EXEC,
        'P': P_ALL,
        'dblp_I': r'execution (provenance|records?|histor|logs?|traces?|data|graphs?|metadata)|run (provenance|history|logs)|runtime provenance|agent executions?',
        'dblp_P': r'agent|agentic|multi-agent|workflow|pipeline',
        'plain': ['execution provenance LLM agents', 'execution records multi-agent systems', 'execution history agentic workflows',
                  'execution logs AI agents', 'execution graph LLM agent', 'runtime provenance workflows',
                  'execution provenance machine learning pipeline'],
    },
}

# Recall test of the outcome group (26/11/2026, rule M13). author first chose "Rerun all as P AND I AND O", then
# put recall first ("mapeamento needs to find all relevant papers"); this variant lost 7 of 32 agent QGS studies and 40
# of 368 selected studies (and_variant/recall.json), so the final strings stay Intervention AND Population (S10, S11 add
# AND Outcome). Harvest mode `and` writes to and_variant/. Original intent: every string
# is Intervention AND Outcome AND Population, with no OR between PICOC elements. The intervention group is the record
# terms of each earlier string (for S4, whose earlier terms were outcomes, the record terms of round 4), the outcome
# group is OUTCOME (the PICOC outcome element) plus any outcome terms the string already had, and the population group
# is unchanged. In the code, 'R' holds the intervention, 'I' the outcome, and 'P' the population, so boolean() and the
# harvest build (R) AND (I) AND (P).
OUTCOME = ['capture', 'capturing', 'storage', 'store', 'query', 'queries', 'querying', 'tracking', 'integration',
           'interoperability', 'integrity', 'audit', 'auditing', 'auditability', 'accountability', 'reproducibility',
           'reproducible', 'debugging', '"failure attribution"', 'explanation', 'explanations', 'explainability']
DBLP_OUTCOME = (r'captur|storage|(^|[^a-z])stor(e|ed|ing)([^a-z]|$)|quer|track|integrat|interoperab|integrity|audit|'
                r'accountab|reproducib|debug|attribution|explain|explanation')
_OLD = {**STRINGS, **STRINGS_WF, **STRINGS_WF2}


def _and(base, intervention, outcome_extra=(), dblp_r=None, dblp_i=None):
    o = list(dict.fromkeys(list(outcome_extra) + OUTCOME))
    return {'name': base['name'] + ' (final search)', 'R': intervention, 'I': o, 'P': base['P'],
            'dblp_R': dblp_r or base['dblp_I'], 'dblp_I': dblp_i or DBLP_OUTCOME, 'dblp_P': base['dblp_P'],
            'plain': base['plain']}


STRINGS_AND = {}
for _k in ('S1', 'S2', 'S3', 'S5', 'S6', 'S7', 'S8', 'S9'):
    STRINGS_AND[_k] = _and(_OLD[_k], _OLD[_k]['I'])
# S4: its earlier terms are outcomes; the intervention group is the record terms of round 4
STRINGS_AND['S4'] = _and(_OLD['S4'], R_RECORD, _OLD['S4']['I'],
                         dblp_r=STRINGS_R4['S10']['dblp_R'], dblp_i=_OLD['S4']['dblp_I'] + '|' + DBLP_OUTCOME)
# S10 and S11 already join record AND outcome (explanation, integration) AND population
for _k in ('S10', 'S11'):
    _b = STRINGS_R4[_k]
    STRINGS_AND[_k] = {'name': _b['name'] + ' (final search)', 'R': _b['R'], 'I': _b['I'], 'P': _b['P'],
                       'dblp_R': _b['dblp_R'], 'dblp_I': _b['dblp_I'], 'dblp_P': _b['dblp_P'], 'plain': _b['plain']}
STRINGS_AND['S12'] = _and(STRINGS_R5['S12'], I_EXEC, dblp_r=STRINGS_R5['S12']['dblp_I'])
STRINGS_AND = dict(sorted(STRINGS_AND.items(), key=lambda kv: int(kv[0][1:])))

# Round 6 (27/11/2026, author: "the query needs to be good enough"): pairs of term families chosen by tools/querypairs.py,
# greedy by selected studies gained per thousand Semantic Scholar records over the twelve strings, at the knee of the
# recall-size curve (about 41,000 records). Each string is record family AND system family.
STRINGS_R6 = {
    'S13': {'name': 'Provenance of language models (round 6)', 'I': ['provenance', 'lineage', '"w3c prov"', '"prov-o"', '"prov-dm"', '"provenance graph"', '"provenance capture"'], 'P': ['llm', 'llms', '"large language model"', '"large language models"', '"language model"', '"language models"'],
            'dblp_I': 'provenance|lineage|w3c prov|prov.o|prov.dm|provenance graph|provenance capture', 'dblp_P': 'llm|llms|large language model|large language models|language model|language models', 'plain': ['provenance llm', 'lineage language models']},
    'S14': {'name': 'Failures and debugging of language models (round 6)', 'I': ['"failure attribution"', '"error attribution"', '"root cause"', 'debugging', '"failure diagnosis"', 'failures', 'failure'], 'P': ['llm', 'llms', '"large language model"', '"large language models"', '"language model"', '"language models"'],
            'dblp_I': 'failure attribution|error attribution|root cause|debugging|failure diagnosis|failures|failure', 'dblp_P': 'llm|llms|large language model|large language models|language model|language models', 'plain': ['failure attribution llm', 'error attribution language models']},
    'S15': {'name': 'Logs and audit trails of agents (round 6)', 'I': ['logs', 'logging', '"audit trail"', '"audit trails"', '"audit log"', '"audit logs"', '"event log"', '"execution log"'], 'P': ['agent', 'agents'],
            'dblp_I': 'logs|logging|audit trail|audit trails|audit log|audit logs|event log|execution log', 'dblp_P': 'agent|agents', 'plain': ['logs agent', 'logging agents']},
    'S16': {'name': 'Provenance of workflows, pipelines, and notebooks (round 6)', 'I': ['provenance', 'lineage', '"w3c prov"', '"prov-o"', '"prov-dm"', '"provenance graph"', '"provenance capture"'], 'P': ['workflow', 'workflows', '"scientific workflow"', 'pipeline', 'pipelines', '"data pipeline"', 'notebook', 'notebooks', 'script', 'scripts', '"workflow management system"'],
            'dblp_I': 'provenance|lineage|w3c prov|prov.o|prov.dm|provenance graph|provenance capture', 'dblp_P': 'workflow|workflows|scientific workflow|pipeline|pipelines|data pipeline|notebook|notebooks|script|scripts|workflow management system', 'plain': ['provenance workflow', 'lineage workflow management system']},
    'S17': {'name': 'Provenance of agents (round 6)', 'I': ['provenance', 'lineage', '"w3c prov"', '"prov-o"', '"prov-dm"', '"provenance graph"', '"provenance capture"'], 'P': ['agent', 'agents'],
            'dblp_I': 'provenance|lineage|w3c prov|prov.o|prov.dm|provenance graph|provenance capture', 'dblp_P': 'agent|agents', 'plain': ['provenance agent', 'lineage agents']},
    'S18': {'name': 'Execution records of agents (round 6)', 'I': ['"execution record"', '"execution records"', '"execution history"', '"execution provenance"', '"execution trace"', '"execution traces"', '"execution data"', '"execution graph"', '"run provenance"', '"runtime provenance"', 'replay'], 'P': ['agent', 'agents'],
            'dblp_I': 'execution record|execution records|execution history|execution provenance|execution trace|execution traces|execution data|execution graph|run provenance|runtime provenance|replay', 'dblp_P': 'agent|agents', 'plain': ['execution record agent', 'execution records agents']},
}
