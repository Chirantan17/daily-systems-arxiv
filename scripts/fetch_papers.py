import os
import random
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

TOPICS = [
    ("distributed-systems", "Distributed & Cluster Computing", "cat:cs.DC"),
    ("security-crypto", "Cryptography & Systems Security", "cat:cs.CR"),
    ("operating-systems", "Operating Systems & Architecture", "cat:cs.OS+OR+cat:cs.AR"),
    ("databases-storage", "Databases & Data Systems", "cat:cs.DB"),
    ("ai-systems", "Edge AI & Vector Retrieval", "cat:cs.IR+OR+cat:cs.LG"),
]

def fetch_topic_papers(query, retries=3, delay=4):
    url = f"https://export.arxiv.org/api/query?search_query={query}&sortBy=submittedDate&sortOrder=descending&max_results=5"
    req = urllib.request.Request(url, headers={"User-Agent": "SystemsResearchIndexer/2.0"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                content = response.read()
            root = ET.fromstring(content)
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            papers = []
            for entry in root.findall("atom:entry", ns):
                title = entry.find("atom:title", ns).text.strip().replace("\n", " ")
                paper_id = entry.find("atom:id", ns).text.strip()
                summary = entry.find("atom:summary", ns).text.strip().replace("\n", " ")
                short_summary = (summary[:135] + "...") if len(summary) > 135 else summary
                cat_elem = entry.find("atom:category", ns)
                cat = cat_elem.attrib.get("term", "cs") if cat_elem is not None else "cs"
                papers.append({
                    "title": title,
                    "url": paper_id,
                    "category": cat,
                    "summary": short_summary
                })
            return papers
        except Exception as e:
            print(f"Retry {attempt + 1} for {query}: {e}")
            if attempt < retries - 1:
                time.sleep(delay)
    return []

def write_topic_digest(slug, label, papers, today):
    os.makedirs("digests", exist_ok=True)
    filepath = os.path.join("digests", f"{slug}.md")
    lines = [
        f"# {label}",
        f"> Automated ArXiv index | Synced: `{today}`\n",
        "| Category | Paper Title | Abstract Preview |",
        "| :--- | :--- | :--- |"
    ]
    if papers:
        for p in papers:
            lines.append(f"| `{p['category']}` | [{p['title']}]({p['url']}) | {p['summary']} |")
    else:
        lines.append(f"| `sync` | No new weekend announcements | Checked `{today}` |")
    lines.append(f"\n*Last indexed: `{today}`*\n")
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

def update_master_readme(today, active_topics):
    header = (
        "# 📚 Daily Systems & Infrastructure Research Index\n\n"
        "> Automated multi-domain pipeline tracking recent ArXiv publications across core systems engineering areas.\n\n"
        f"### Master Index Sync: `{today}`\n\n"
        "| Domain | Digest File | Status |\n"
        "| :--- | :--- | :--- |\n"
    )
    rows = []
    for slug, label, _ in TOPICS:
        status = "✅ Updated today" if slug in active_topics else "⏸️ Cached"
        rows.append(f"| **{label}** | [`digests/{slug}.md`](digests/{slug}.md) | {status} |")
    footer = f"\n---\n*Maintained via GitHub Actions CI pipeline • Last run: `{today}`*\n"
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(header + "\n".join(rows) + footer)

if __name__ == "__main__":
    import sys
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"

    if mode == "index":
        update_master_readme(today, [t[0] for t in TOPICS])
    else:
        for slug, label, query in TOPICS:
            if mode == slug:
                papers = fetch_topic_papers(query)
                write_topic_digest(slug, label, papers, today)
