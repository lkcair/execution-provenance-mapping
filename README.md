# Execution Provenance Mapping

Data and scripts for *A Systematic Mapping of Execution Provenance from Workflows to Multi-Agent AI Systems*.

| Folder | What it holds |
|---|---|
| `protocol` | inclusion and exclusion criteria, extraction form, search string, the Scopus and arXiv queries as run, and the brief of every reading and check |
| `search` | the preprints that the arXiv interface returned, the identifiers that the string matches, and the script that applies the string to them |
| `selection` | every distinct record of the search with its readings, the stage it reached, and the criterion and reason of its exclusion (`records.tsv`); full-text and final-stage decisions; the benchmark studies with the reason for each choice |
| `snowballing` | the studies that pass the selection with their origin and direction, the citation links, and the iterations |
| `trial_searches` | the trial strings, their records, and the automatic stage of each record |
| `readings` | the output of every title-and-abstract reading, full-text reading, and blind second full reading, with the decisions on disagreements |
| `checks` | the checks of the extracted values against the full texts |
| `extraction` | the classification of every selected study and the corrections applied to it |
| `analysis` | the scripts that computed every count, table, and figure, the macros of every number in the paper, and the data behind the figures |

Run with Python 3.8 or later (standard library only):

```bash
python3 analysis/reproduce.py   # recomputes the counts of the search, selection, and snowballing; prints "40 of 40 counts match the paper"
python3 search/apply_string.py  # applies the search string to the returned arXiv preprints
```

Tables are tab-separated with a header row, and record keys are the same in every table. Full texts and the abstracts
of Scopus and other publishers are not included, since their licenses do not allow it; every record keeps its DOI or
arXiv identifier. The analyses over the full texts are given by their results per study in `analysis/expected/m12.json`.
The scripts in `analysis/scripts` ran on the full working data; local paths in them and in the briefs are replaced by
placeholders such as `<tmp>`.

Data under CC BY 4.0, code under the MIT License, arXiv metadata under CC0 (`LICENSE`).
