"""
prepare_dataset.py — STEP 1 (Data Science): Data Preprocessing & EDA Pipeline.

Streams the 3 raw Kaggle LinkedIn CSV files (~6.2 GB total) WITHOUT crashing RAM,
cleans missing/duplicate/bad rows, joins them on `job_link`, and saves:
  1. data/jobs_clean.csv   — Fast, cleaned, joined dataset for Skillora matching
  2. data/eda_stats.json   — Precomputed EDA statistics for pages/0_Dataset_EDA.py

Usage (from project root):
    python prepare_dataset.py
    python prepare_dataset.py --max-jobs 10000
    python prepare_dataset.py --postings path1 --skills path2 --summary path3
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Set

# Increase CSV field size limit because job summaries can be long text
csv.field_size_limit(min(sys.maxsize, 2**31 - 1))

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUT_CSV = DATA_DIR / "jobs_clean.csv"
OUT_EDA = DATA_DIR / "eda_stats.json"

DEFAULT_POSTINGS = BASE_DIR / "linkedin_job_postings.csv"
DEFAULT_SKILLS = Path(r"C:\Users\Mr.Patel\OneDrive\Desktop\SMART JOB ANALYZER\Data\job_skills.csv")
DEFAULT_SUMMARY = Path(r"C:\Users\Mr.Patel\OneDrive\Desktop\SMART JOB ANALYZER\Data\job_summary.csv")

# Keyword buckets to give every job a clean domain/category for EDA & balanced sampling
CATEGORY_KEYWORDS = {
    "Data Science & AI": [
        "data scientist", "data analyst", "machine learning", "ai engineer",
        "business intelligence", "bi analyst", "analytics", "nlp", "deep learning",
        "data engineer", "statistician",
    ],
    "Software & IT": [
        "software engineer", "software developer", "full stack", "frontend", "front end",
        "backend", "back end", "web developer", "java developer", "python developer",
        "devops", "cloud engineer", "cybersecurity", "security analyst", "network engineer",
        "systems engineer", "mobile developer", "android", "ios", "qa engineer", "sdet",
        "database administrator", "it support",
    ],
    "Design & Product": [
        "ui/ux", "ux designer", "ui designer", "product designer", "graphic designer",
        "product manager", "scrum master", "agile coach",
    ],
    "Finance & Accounting": [
        "financial analyst", "accountant", "accounting", "finance manager",
        "auditor", "tax", "investment", "banking", "controller", "bookkeeper",
    ],
    "Marketing & Sales": [
        "marketing", "seo", "social media", "content writer", "copywriter",
        "sales", "account executive", "business development", "brand manager",
    ],
    "Engineering (Core)": [
        "mechanical engineer", "electrical engineer", "civil engineer",
        "industrial engineer", "manufacturing engineer", "chemical engineer",
        "embedded", "hardware engineer", "robotics", "controls engineer", "cad",
    ],
    "Healthcare": [
        "nurse", "registered nurse", "pharmacist", "physician", "therapist",
        "medical", "clinical", "healthcare", "dental",
    ],
    "HR & Operations": [
        "human resources", "recruiter", "hr ", "operations manager",
        "supply chain", "logistics", "project manager", "program manager",
    ],
}

# Common mojibake fixes seen in scraped LinkedIn descriptions
ENCODING_FIXES = {
    "\u00e2\u20ac\u2122": "'",
    "\u00e2\u20ac\u02dc": "'",
    "\u00e2\u20ac\u0153": '"',
    "\u00e2\u20ac\u009d": '"',
    "\u00e2\u20ac\u201c": "-",
    "\u00e2\u20ac\u201d": "-",
    "\u00e2\u20ac\u00a2": "•",
    "\u00c2\u00a0": " ",
    "\u00a0": " ",
    "â€™": "'",
    "â€˜": "'",
    "â€œ": '"',
    "â€\x9d": '"',
    "â€“": "-",
    "â€”": "-",
    "â€¢": "•",
    "Â": "",
}


def clean_text(text: str, max_len: int = 0) -> str:
    """Fix bad characters, strip HTML tags, and collapse extra whitespace."""
    if not text:
        return ""
    s = html.unescape(text)
    for bad, good in ENCODING_FIXES.items():
        if bad in s:
            s = s.replace(bad, good)
    # Remove any leftover HTML tags like <br>, <b>, etc.
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s)
    # Remove stray space before punctuation introduced by stripped tags
    s = re.sub(r"\s+([!?.,;:])", r"\1", s).strip()
    if max_len > 0 and len(s) > max_len:
        s = s[:max_len].rsplit(" ", 1)[0] + "..."
    return s


def parse_skill_list(raw_skills: str) -> List[str]:
    """Split comma-separated skills string, trim whitespace, and remove duplicates."""
    if not raw_skills:
        return []
    seen = set()
    cleaned: List[str] = []
    for item in raw_skills.split(","):
        skill = clean_text(item)
        # Drop empty entries or junk single punctuation tokens
        if len(skill) < 2:
            continue
        key = skill.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(skill)
    return cleaned


def classify_job(title: str) -> str:
    """Assign each job posting to a broad industry/domain category using title keywords."""
    low = (title or "").lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in low for kw in keywords):
            return category
    return "Other"


def bucket_count(value: int, ranges: List[tuple]) -> str:
    """Map an integer count to a clean, non-overlapping bin label like '6-10'."""
    for lo, hi, label in ranges:
        if hi is None:
            if value >= lo:
                return label
        elif lo <= value <= hi:
            return label
    return ranges[-1][2]


def load_env_default(key: str, fallback: Path) -> Path:
    """Read an optional override path from .env without requiring python-dotenv."""
    env_val = os.getenv(key)
    if env_val and Path(env_val).exists():
        return Path(env_val)
    env_file = BASE_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.strip().startswith(f"{key}="):
                val = line.split("=", 1)[1].strip().strip('"').strip("'")
                if val and Path(val).exists():
                    return Path(val)
    return fallback


def run_pipeline(
    postings_path: Path,
    skills_path: Path,
    summary_path: Path,
    max_jobs: int = 12000,
    per_category_cap: int = 2000,
) -> Dict:
    """Execute the 3-step streaming preprocessing & EDA pipeline."""
    t0 = time.time()
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    for label, p in [("postings", postings_path), ("skills", skills_path), ("summary", summary_path)]:
        if not p.exists():
            raise FileNotFoundError(f"Could not find {label} CSV at: {p}")

    # ------------------------------------------------------------------
    # STEP 1: Stream & clean linkedin_job_postings.csv (+ full EDA stats)
    # ------------------------------------------------------------------
    print(f"[1/3] Reading & cleaning postings: {postings_path.name} ...")
    raw_postings = 0
    duplicates_removed = 0
    missing_counts = {"job_link": 0, "job_title": 0, "company": 0, "job_location": 0, "job_level": 0, "job_type": 0}
    dropped_no_title_or_link = 0
    dropped_no_summary_flag = 0

    seen_links: Set[str] = set()
    country_counts: Counter = Counter()
    city_counts: Counter = Counter()
    level_counts: Counter = Counter()
    type_counts: Counter = Counter()
    title_counts: Counter = Counter()
    company_counts: Counter = Counter()
    category_counts_full: Counter = Counter()

    # Keep a balanced sample of postings across categories for Skillora matching
    selected_postings: Dict[str, Dict[str, str]] = {}
    selected_per_cat: Counter = Counter()

    with open(postings_path, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw_postings += 1
            link = (row.get("job_link") or "").strip()
            title = clean_text(row.get("job_title") or "")
            company = clean_text(row.get("company") or "")
            location = clean_text(row.get("job_location") or "")
            city = clean_text(row.get("search_city") or "")
            country = clean_text(row.get("search_country") or "") or "Unknown"
            level = clean_text(row.get("job_level") or "") or "Unspecified"
            job_type = clean_text(row.get("job_type") or "") or "Unspecified"
            got_summary = (row.get("got_summary") or "").strip().lower()
            got_ner = (row.get("got_ner") or "").strip().lower()

            # Track missing values BEFORE cleaning
            if not link:
                missing_counts["job_link"] += 1
            if not title:
                missing_counts["job_title"] += 1
            if not company:
                missing_counts["company"] += 1
            if not location:
                missing_counts["job_location"] += 1
            if level == "Unspecified":
                missing_counts["job_level"] += 1
            if job_type == "Unspecified":
                missing_counts["job_type"] += 1

            # Drop unusable rows
            if not link or not title:
                dropped_no_title_or_link += 1
                continue

            # Deduplicate by job_link
            if link in seen_links:
                duplicates_removed += 1
                continue
            seen_links.add(link)

            if got_summary != "t" or got_ner != "t":
                dropped_no_summary_flag += 1
                continue

            # Update FULL-dataset EDA counters
            category = classify_job(title)
            country_counts[country] += 1
            if city:
                city_counts[city] += 1
            level_counts[level] += 1
            type_counts[job_type] += 1
            title_counts[title] += 1
            if company:
                company_counts[company] += 1
            category_counts_full[category] += 1

            # Balanced sampling: prioritize relevant/diverse categories
            if len(selected_postings) < max_jobs:
                cap = per_category_cap if category != "Other" else min(per_category_cap // 2, 1000)
                if selected_per_cat[category] < cap:
                    selected_postings[link] = {
                        "job_link": link,
                        "title": title,
                        "company": company or "Unknown Company",
                        "location": location or country,
                        "city": city,
                        "country": country,
                        "job_level": level,
                        "job_type": job_type,
                        "category": category,
                    }
                    selected_per_cat[category] += 1

            if raw_postings % 250000 == 0:
                print(f"    ... processed {raw_postings:,} postings ({len(selected_postings):,} sampled)")

    clean_postings_total = len(seen_links) - dropped_no_summary_flag
    print(
        f"    Done! Raw={raw_postings:,}, Usable={clean_postings_total:,}, "
        f"Sampled for join={len(selected_postings):,} ({time.time() - t0:.1f}s)"
    )

    # ------------------------------------------------------------------
    # STEP 2: Stream job_skills.csv (+ global skill frequency EDA!)
    # ------------------------------------------------------------------
    t1 = time.time()
    print(f"[2/3] Streaming skills: {skills_path.name} ...")
    raw_skills_rows = 0
    matched_skills_global = 0
    global_skill_counts: Counter = Counter()
    skill_count_bins: Counter = Counter()
    skill_ranges = [
        (1, 5, "1-5"),
        (6, 10, "6-10"),
        (11, 15, "11-15"),
        (16, 20, "16-20"),
        (21, 30, "21-30"),
        (31, 50, "31-50"),
        (51, None, "51+"),
    ]
    skills_found_for_sample = 0

    with open(skills_path, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw_skills_rows += 1
            link = (row.get("job_link") or "").strip()
            if not link:
                continue

            raw_skill_str = row.get("job_skills") or ""
            skills = parse_skill_list(raw_skill_str)
            if not skills:
                continue

            # Global EDA counts across ALL rows in job_skills.csv
            matched_skills_global += 1
            skill_count_bins[bucket_count(len(skills), skill_ranges)] += 1
            for sk in skills:
                global_skill_counts[sk.lower()] += 1

            # Store clean skills list for our sampled jobs
            if link in selected_postings:
                selected_postings[link]["skills"] = skills  # type: ignore[assignment]
                skills_found_for_sample += 1

            if raw_skills_rows % 250000 == 0:
                print(f"    ... processed {raw_skills_rows:,} skill rows ({skills_found_for_sample:,} matched sample)")

    print(
        f"    Done! Skill rows={raw_skills_rows:,}, Non-empty={matched_skills_global:,}, "
        f"Matched sample={skills_found_for_sample:,} ({time.time() - t1:.1f}s)"
    )

    # Keep only sampled postings that actually got skills
    target_with_skills = {
        link: rec for link, rec in selected_postings.items() if rec.get("skills")
    }

    # ------------------------------------------------------------------
    # STEP 3: Stream job_summary.csv (stops early once all targets match!)
    # ------------------------------------------------------------------
    t2 = time.time()
    print(f"[3/3] Streaming summaries: {summary_path.name} ...")
    raw_summary_rows = 0
    matched_summaries = 0
    word_count_bins: Counter = Counter()
    word_ranges = [
        (0, 150, "0-150"),
        (151, 300, "151-300"),
        (301, 500, "301-500"),
        (501, 750, "501-750"),
        (751, 1000, "751-1000"),
        (1001, None, "1001+"),
    ]
    target_remaining = len(target_with_skills)

    with open(summary_path, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw_summary_rows += 1
            link = (row.get("job_link") or "").strip()
            if link not in target_with_skills:
                continue

            raw_summary = row.get("job_summary") or ""
            cleaned = clean_text(raw_summary, max_len=2000)
            if len(cleaned) < 40:
                continue

            words = len(cleaned.split())
            word_count_bins[bucket_count(words, word_ranges)] += 1

            rec = target_with_skills[link]
            rec["description"] = cleaned
            rec["word_count"] = str(words)
            matched_summaries += 1
            target_remaining -= 1

            if target_remaining == 0:
                print(f"    Early stop! Matched all {matched_summaries:,} sampled jobs.")
                break

            if raw_summary_rows % 250000 == 0:
                print(f"    ... scanned {raw_summary_rows:,} summaries ({matched_summaries:,} matched)")

    print(f"    Done! Matched summaries={matched_summaries:,} ({time.time() - t2:.1f}s)")

    # ------------------------------------------------------------------
    # SAVE CLEAN JOINED CSV (data/jobs_clean.csv)
    # ------------------------------------------------------------------
    final_rows = [rec for rec in target_with_skills.values() if rec.get("description")]
    fieldnames = [
        "job_link", "title", "company", "location", "city", "country",
        "job_level", "job_type", "category", "skill_count", "word_count",
        "skills", "description",
    ]
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for rec in final_rows:
            skills_list = rec["skills"]
            writer.writerow(
                {
                    "job_link": rec["job_link"],
                    "title": rec["title"],
                    "company": rec["company"],
                    "location": rec["location"],
                    "city": rec["city"],
                    "country": rec["country"],
                    "job_level": rec["job_level"],
                    "job_type": rec["job_type"],
                    "category": rec["category"],
                    "skill_count": len(skills_list),
                    "word_count": rec["word_count"],
                    "skills": "|".join(skills_list),
                    "description": rec["description"],
                }
            )

    # Order histogram bins nicely
    skill_bin_order = [label for _, _, label in skill_ranges]
    ordered_skill_bins = {k: skill_count_bins.get(k, 0) for k in skill_bin_order if skill_count_bins.get(k, 0) > 0}
    word_bin_order = [label for _, _, label in word_ranges]
    ordered_word_bins = {k: word_count_bins.get(k, 0) for k in word_bin_order if word_count_bins.get(k, 0) > 0}

    # Build top skills dict from global job_skills.csv scan
    top_skills_global = [
        {"skill": sk.title(), "count": cnt}
        for sk, cnt in global_skill_counts.most_common(30)
    ]

    # Sample-specific skill counts for comparison in EDA
    sample_skill_counts: Counter = Counter()
    sample_cat_counts: Counter = Counter()
    for rec in final_rows:
        sample_cat_counts[rec["category"]] += 1
        for sk in rec["skills"]:
            sample_skill_counts[sk.lower()] += 1

    eda_stats = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "processing_seconds": round(time.time() - t0, 1),
        "pipeline_funnel": {
            "raw_postings_rows": raw_postings,
            "duplicates_removed": duplicates_removed,
            "dropped_missing_title_or_link": dropped_no_title_or_link,
            "dropped_no_summary_or_skills_flag": dropped_no_summary_flag,
            "usable_unique_postings": clean_postings_total,
            "raw_skills_rows": raw_skills_rows,
            "non_empty_skills_rows": matched_skills_global,
            "scanned_summary_rows": raw_summary_rows,
            "final_clean_joined_jobs": len(final_rows),
        },
        "missing_values_before_cleaning": missing_counts,
        "top_skills_global": top_skills_global,
        "top_skills_sample": [
            {"skill": sk.title(), "count": cnt}
            for sk, cnt in sample_skill_counts.most_common(20)
        ],
        "top_job_titles": [
            {"title": t, "count": c} for t, c in title_counts.most_common(15)
        ],
        "top_companies": [
            {"company": co, "count": c} for co, c in company_counts.most_common(15)
        ],
        "countries": dict(country_counts.most_common(10)),
        "top_cities": [
            {"city": ct, "count": c} for ct, c in city_counts.most_common(15)
        ],
        "job_levels": dict(level_counts.most_common(10)),
        "job_types": dict(type_counts.most_common(10)),
        "categories_full_dataset": dict(category_counts_full.most_common(15)),
        "categories_clean_sample": dict(sample_cat_counts.most_common(15)),
        "skill_count_distribution": ordered_skill_bins,
        "word_count_distribution": ordered_word_bins,
        "output_files": {
            "clean_csv": str(OUT_CSV.relative_to(BASE_DIR)),
            "clean_csv_mb": round(OUT_CSV.stat().st_size / (1024 * 1024), 2),
        },
    }

    with open(OUT_EDA, "w", encoding="utf-8") as f:
        json.dump(eda_stats, f, indent=2)

    print(
        f"\n✅ Finished in {eda_stats['processing_seconds']}s!\n"
        f"   • Clean joined CSV : {OUT_CSV} ({eda_stats['output_files']['clean_csv_mb']} MB, {len(final_rows):,} jobs)\n"
        f"   • EDA summary JSON : {OUT_EDA}"
    )
    return eda_stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Preprocess & compute EDA for the 3 LinkedIn job CSV files.")
    parser.add_argument("--postings", type=Path, default=load_env_default("LINKEDIN_POSTINGS_CSV", DEFAULT_POSTINGS))
    parser.add_argument("--skills", type=Path, default=load_env_default("LINKEDIN_SKILLS_CSV", DEFAULT_SKILLS))
    parser.add_argument("--summary", type=Path, default=load_env_default("LINKEDIN_SUMMARY_CSV", DEFAULT_SUMMARY))
    parser.add_argument("--max-jobs", type=int, default=12000, help="Number of clean joined jobs to save (default: 12000)")
    parser.add_argument("--per-cat-cap", type=int, default=2000, help="Max jobs per domain category for balance")
    args = parser.parse_args()

    run_pipeline(
        postings_path=args.postings,
        skills_path=args.skills,
        summary_path=args.summary,
        max_jobs=args.max_jobs,
        per_category_cap=args.per_cat_cap,
    )


if __name__ == "__main__":
    main()
