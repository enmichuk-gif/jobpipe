import re, json

html = open("data/raw/hh-140152921.html", encoding="utf-8").read()

out = []

# JSON-LD JobPosting: extract hiringOrganization and other fields
for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
    blob = m.group(1)
    try:
        data = json.loads(blob)
    except Exception:
        continue
    if data.get("@type") == "JobPosting":
        out.append("JOBPOSTING:")
        out.append("title: " + str(data.get("title")))
        out.append("description_len: " + str(len(data.get("description", ""))))
        ho = data.get("hiringOrganization") or {}
        out.append("hiringOrganization type: " + str(ho.get("@type")))
        out.append("hiringOrganization name: " + str(ho.get("name")))
        jl = data.get("jobLocation") or {}
        out.append("jobLocation: " + str(jl))
        sal = data.get("salary") or {}
        out.append("salary: " + str(sal))
        emp = data.get("employmentType") or []
        out.append("employmentType: " + str(emp))
        out.append("datePosted: " + str(data.get("datePosted")))
        out.append("identifier: " + str(data.get("identifier")))
        out.append("----")

# Also grab the main JSON state if present (hh __NEXT_DATA__-like)
for key in ['"hiringOrganization"', '"employer"', '"companyName"']:
    idxs = [m.start() for m in re.finditer(re.escape(key), html)]
    out.append(f"{key}: {len(idxs)} occurrences at {idxs[:5]}")

open("tools/_employer_find.txt", "w", encoding="utf-8").write("\n".join(out))
print("written")
