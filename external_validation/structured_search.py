# -*- coding: utf-8 -*-
"""Lightweight structured search record for the ESM (run 20 December 2026).

Searches PubMed (E-utilities) and Europe PMC (REST) for prior debt-for-health
and rehabilitation priority-setting rules.  Writes structured_search_log.json
and prints counts and titles for manual screening.
"""
import json
import os
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
QUERIES = {
    "Q1": '("debt-for-health" OR "debt for health" OR "debt-for-development" OR "debt swap" OR "debt relief") AND (rehabilitation OR stroke)',
    "Q2": '("debt-for-health" OR "debt for health" OR "debt-for-development" OR "debt swap" OR "debt relief") AND ("health financing" OR "priority setting" OR "resource allocation" OR "health system")',
    "Q3": '(rehabilitation OR stroke) AND ("priority setting" OR "resource allocation") AND ("health financing" OR "health expenditure") AND (gap OR index OR benchmark)',
    "Q4": '(physiotherapist OR physiotherapy) AND ("health expenditure" OR "health financing") AND (density OR workforce) AND (countries OR cross-national OR global)',
}


def get(url, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=40) as r:
                return json.load(r)
        except Exception as e:
            if k == tries - 1:
                raise
            time.sleep(1.5)


def pubmed(q, retmax=200):
    u = ("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json"
         "&retmax=%d&term=%s" % (retmax, urllib.parse.quote(q)))
    d = get(u)["esearchresult"]
    ids = d["idlist"]
    out = []
    if ids:
        u2 = ("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&retmode=json&id="
              + ",".join(ids))
        s = get(u2)["result"]
        for i in ids:
            x = s.get(i, {})
            out.append({"id": i, "title": x.get("title", ""),
                        "journal": x.get("fulljournalname", ""), "year": x.get("pubdate", "")[:4]})
    return int(d["count"]), out


def epmc(q, pagesize=100):
    u = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&pageSize=%d&query=%s"
         % (pagesize, urllib.parse.quote(q)))
    d = get(u)
    out = [{"id": x.get("pmid") or x.get("id", ""), "title": x.get("title", ""),
            "journal": x.get("journalTitle", ""), "year": str(x.get("pubYear", ""))}
           for x in d.get("resultList", {}).get("result", [])]
    return int(d["hitCount"]), out


def main():
    log = {}
    for k, q in QUERIES.items():
        pn, pl = pubmed(q)
        en, el = epmc(q)
        log[k] = {"query": q, "pubmed": {"count": pn, "records": pl[:60]},
                  "europepmc": {"count": en, "records": el[:60]}}
        print("\n==", k, "PubMed", pn, "| Europe PMC", en)
        print(q)
        for x in pl[:15]:
            print("  PM", x["id"], x["year"], x["journal"][:35], "|", x["title"][:130])
        for x in el[:15]:
            print("  EP", x["id"], x["year"], x["journal"][:35], "|", x["title"][:130])
        time.sleep(0.6)
    with open(os.path.join(HERE, "structured_search_log.json"), "w", encoding="utf-8") as f:
        json.dump({"date": "2026-12-20", "log": log}, f, ensure_ascii=False, indent=1)
    print("\nWROTE structured_search_log.json")


if __name__ == "__main__":
    main()
