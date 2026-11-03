# Pye

Turning franchise disclosure documents (FDDs) into contactable franchisee lists, targeting
operators running 4 to 20 units. Outreach is **email only** because Ahmed is in Pakistan.

```
pipeline/  build_leads.py
data/      raw + derived lead data
docs/      finished docs. docs/drafts/ holds DRAFT and READY working files
spike/     throwaway experiments
```

## What was already measured, do not re-litigate

**FDD Item 20 is several different tables, and they are not equally useful.** The operating-outlet
list is about 0.05% contactable. The "signed but not yet open" table is 100% contactable. Start
there.

**Domain-finding enrichment does not work here.** Measured 5% real hit rate with 55% wrong-company
false positives. Domain-keyed providers guess from the business name and confidently return the
wrong company. Use person-database providers instead.

**Civic open data beats Secretary-of-State sites for resolving LLC owners.** City licence data
resolved Chicago at 100%. SoS registries are bot-walled. Minnesota CARDS works. California is
bot-walled.
