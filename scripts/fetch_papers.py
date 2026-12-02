import os
import random
import sys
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
    ("networking-protocols", "Computer Networks & Protocols", "cat:cs.NI"),
    ("compilers-pl", "Compilers & Programming Languages", "cat:cs.PL"),
    ("software-engineering", "Software Engineering & Testing", "cat:cs.SE"),
    ("hardware-simd", "Hardware Architecture & Accelerators", "cat:cs.AR"),
    ("machine-learning-sys", "ML Systems & Optimization", "cat:cs.DC+AND+cat:cs.LG"),
]

def fetch_topic_papers(query, retries=3, delay=5):
    url = f"https://export.arxiv.org/api/query?search_query={query}&sortBy=submittedDate&sortOrder=descending&max_results=5"
    req = urllib.request.Request(url, headers={"User-Agent": "SystemsResearchIndexer/3.1"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=25) as response:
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
                time.sleep(delay * (attempt + 1))
    return []

def write_topic_digest(slug, label, papers, timestamp):
    os.makedirs("digests", exist_ok=True)
    filepath = os.path.join("digests", f"{slug}.md")
    lines = [
        f"# {label}",
        f"> Automated ArXiv index | Synced: `{timestamp}`\n",
        "| Category | Paper Title | Abstract Preview |",
        "| :--- | :--- | :--- |"
    ]
    if papers:
        for p in papers:
            lines.append(f"| `{p['category']}` | [{p['title']}]({p['url']}) | {p['summary']} |")
    else:
        lines.append(f"| `sync` | API queue checked — no new weekend papers | `{timestamp}` |")
    lines.append(f"\n*Last verified: `{timestamp}`*\n")
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

def update_master_readme(timestamp):
    header = (
        "# 📚 Daily Systems & Infrastructure Research Index\n\n"
        "> Automated multi-domain pipeline tracking recent ArXiv publications across 10 core systems & AI engineering domains.\n\n"
        f"### Master Index Sync: `{timestamp}`\n\n"
        "| Domain | Digest File | Status |\n"
        "| :--- | :--- | :--- |\n"
    )
    rows = []
    for slug, label, _ in TOPICS:
        rel_path = f"digests/{slug}.md"
        if os.path.exists(rel_path):
            rows.append(f"| **{label}** | [`{rel_path}`]({rel_path}) | ✅ Active |")
        else:
            rows.append(f"| **{label}** | `{rel_path}` | ⏳ Queued |")
    footer = f"\n---\n*Maintained via GitHub Actions CI pipeline • Last sync: `{timestamp}`*\n"
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(header + "\n".join(rows) + footer)

if __name__ == "__main__":
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    mode = sys.argv[1] if len(sys.argv) > 1 else "index"

    if mode == "index":
        update_master_readme(now_utc)
    else:
        time.sleep(random.uniform(3.0, 5.0))
        for slug, label, query in TOPICS:
            if mode == slug:
                papers = fetch_topic_papers(query)
                write_topic_digest(slug, label, papers, now_utc)
