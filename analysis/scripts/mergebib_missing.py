"""Append to the real studies.bib only the entries it lacks, taken from a genresults copy; never rewrite existing ones."""
import re, sys
real, gen = sys.argv[1], sys.argv[2]
def entries(text):
    out = {}
    for m in re.finditer(r"@\w+\{([^,]+),.*?\n\}\n?", text, re.S):
        out[m.group(1).strip()] = m.group(0)
    return out
r = open(real).read()
have = entries(r)
new = {k: v for k, v in entries(open(gen).read()).items() if k not in have}
add = []
for k, v in new.items():
    v = re.sub(r"(  title = \{.*)", lambda m: m.group(1).replace(" - ", ": "), v)
    if re.search(r"author = \{[^}]*[^\x00-\x7f]", v):
        print("non-ASCII author, check accents:", k)
    add.append(v if v.endswith("\n") else v + "\n")
if "--apply" in sys.argv:
    with open(real, "a") as f:
        f.write("\n" + "\n".join(add))
print(len(new), "missing entries", "appended" if "--apply" in sys.argv else "(dry run)")
