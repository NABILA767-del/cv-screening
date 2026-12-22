import pandas as pd
import json
import re

# 1. Lire postings.csv
cols = ["job_id", "title", "description", "skills_desc", "formatted_experience_level"]
df = pd.read_csv("data/linkedin/postings.csv", usecols=cols, nrows=100000)
print("Postings chargés:", len(df))

# 2. Filtres stricts par catégorie (mots-clés dans le titre uniquement)
categories = {
    "INFORMATION-TECHNOLOGY": [r"\bIT\b", r"\bSupport\b", r"\bNetwork\b", r"\bSystem", r"\bHelpdesk\b", r"\bTechnician\b", r"\bSoftware\b", r"\bCloud\b"],
    "HR": [r"\bHR\b", r"Human Resources", r"\bRecruiter\b", r"\bTalent Acquisition\b"],
    "ACCOUNTANT": [r"\bAccountant\b", r"\bAccounting\b", r"\bBookkeeper\b"],
    "SALES": [r"\bSales\b", r"Business Development", r"\bAccount Executive\b"],
    "DIGITAL-MEDIA": [r"Digital Marketing", r"Social Media", r"Content Marketing", r"\bSEO\b", r"\bMarketing Coordinator\b"],
}

# 3. Compétences typiques par catégorie (à détecter dans description/skills_desc)
skills_by_cat = {
    "INFORMATION-TECHNOLOGY": ["sql", "windows", "linux", "networking", "troubleshooting", "active directory", "vmware", "help desk"],
    "HR": ["recruitment", "onboarding", "payroll", "employee relations", "hris", "training", "compliance"],
    "ACCOUNTANT": ["accounts payable", "accounts receivable", "general ledger", "reconciliation", "excel", "financial reporting", "quickbooks"],
    "SALES": ["sales", "crm", "negotiation", "customer service", "lead generation", "salesforce"],
    "DIGITAL-MEDIA": ["social media", "content creation", "seo", "photoshop", "copywriting", "google analytics", "wordpress"],
}

jobs = []
for cat, patterns in categories.items():
    pat = "|".join(patterns)
    sub = df[df["title"].fillna("").str.contains(pat, case=False, na=False, regex=True)]
    sub = sub[sub["description"].notna() & (sub["description"].str.len() > 200)]
    print(f"\n{cat} → {len(sub)} postings trouvés")
    if sub.empty:
        continue
    row = sub.iloc[0]
    text = (str(row.get("description", "")) + " " + str(row.get("skills_desc", ""))).lower()
    found = [s for s in skills_by_cat[cat] if re.search(r'\b' + re.escape(s) + r'\b', text)]
    # Complète à 5 si moins trouvé
    missing = [s for s in skills_by_cat[cat] if s not in found]
    found = (found + missing)[:5]

    exp = str(row.get("formatted_experience_level", "") or "")
    min_years = 2
    m = re.search(r'(\d+)', exp)
    if m:
        min_years = int(m.group(1))

    jobs.append({
        "job_id": f"job_{cat.lower().replace('-', '_')}_linkedin",
        "title": str(row["title"])[:120],
        "category": cat,
        "required_skills": found,
        "min_years_experience": min_years,
        "description": str(row["description"])[:400],
    })

json.dump(jobs, open("data/jobs_linkedin.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"\n✅ {len(jobs)} offres LinkedIn → data/jobs_linkedin.json")
for j in jobs:
    print(f"  - {j['job_id']} | {j['title']} | {len(j['required_skills'])} skills | exp {j['min_years_experience']} ans")
    print(f"     skills: {j['required_skills']}")
