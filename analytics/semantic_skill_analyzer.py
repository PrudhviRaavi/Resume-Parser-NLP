"""
Semantic Skill Intelligence (Phase 9.1).

Upgrades Phase 7.2 skill_analyzer into semantic domain classification,
local technology relationship mapping, and overlap/redundancy analysis
without duplicating dictionaries or claiming proficiency.
"""

from collections import defaultdict
from typing import Any, Dict, List

from analytics.skill_analyzer import SkillAnalysisError, analyze_skills
from data.skills_dictionary import SKILLS_DICTIONARY


class SemanticSkillError(Exception):
    """Raised when semantic skill analysis input is invalid."""


# Map canonical skills & base categories into finer semantic domains.
_SEMANTIC_DOMAIN_OVERRIDES: Dict[str, str] = {
    "React": "Frontend development",
    "Next.js": "Frontend development",
    "Angular": "Frontend development",
    "Vue.js": "Frontend development",
    "Bootstrap": "Frontend development",
    "Tailwind CSS": "Frontend development",
    "jQuery": "Frontend development",
    "HTML": "Frontend development",
    "CSS": "Frontend development",
    "Node.js": "Backend development",
    "Express.js": "Backend development",
    "Django": "Backend development",
    "Flask": "Backend development",
    "FastAPI": "Backend development",
    "Spring Boot": "Backend development",
    "REST API": "Backend development",
    "GraphQL": "Backend development",
    "WebSocket": "Backend development",
    "Celery": "Backend development",
    "Prisma": "Backend development",
    "JWT": "Backend development",
    "Docker": "Cloud and DevOps",
    "Kubernetes": "Cloud and DevOps",
    "AWS": "Cloud and DevOps",
    "Microsoft Azure": "Cloud and DevOps",
    "Google Cloud": "Cloud and DevOps",
    "CI/CD": "Cloud and DevOps",
    "Vercel": "Cloud and DevOps",
    "Netlify": "Cloud and DevOps",
    "Render": "Cloud and DevOps",
    "Linux": "Operating systems",
    "Windows": "Operating systems",
    "Git": "Software engineering tools",
    "GitHub": "Software engineering tools",
    "GitLab": "Software engineering tools",
    "Postman": "Software engineering tools",
    "VS Code": "Software engineering tools",
    "PyCharm": "Software engineering tools",
    "Jupyter Notebook": "Software engineering tools",
    "Figma": "Software engineering tools",
    "Pandas": "Data Science",
    "NumPy": "Data Science",
    "Matplotlib": "Data Science",
    "Plotly": "Data Science",
    "Scikit-learn": "AI and Machine Learning",
    "TensorFlow": "AI and Machine Learning",
    "PyTorch": "AI and Machine Learning",
    "Keras": "AI and Machine Learning",
    "OpenCV": "AI and Machine Learning",
    "Selenium": "Testing and automation",
    "Pytest": "Testing and automation",
    "JUnit": "Testing and automation",
    "Cybersecurity": "Cybersecurity",
    "OWASP": "Cybersecurity",
    "Nmap": "Cybersecurity",
    "Wireshark": "Cybersecurity",
}

_BASE_TO_SEMANTIC: Dict[str, str] = {
    "Programming Languages": "Programming languages",
    "Databases": "Databases",
    "AI & Machine Learning": "AI and Machine Learning",
    "Data Analysis & Visualization": "Data Science",
    "Tools & Platforms": "Software engineering tools",
    "Frameworks & Libraries": "Backend development",
    "Development & Other Technologies": "Other technical skills",
}

# Local maintainable technology relationship knowledge graph.
SKILL_RELATIONSHIPS: Dict[str, Dict[str, Any]] = {
    "React": {"role": "Frontend UI Library", "ecosystem": "Frontend development", "related": ["JavaScript", "TypeScript", "Next.js"]},
    "Next.js": {"role": "Full-stack React Framework", "ecosystem": "Frontend development", "related": ["React", "TypeScript", "Node.js"]},
    "FastAPI": {"role": "Async Python Web Framework", "ecosystem": "Backend development", "related": ["Python", "REST API", "PostgreSQL"]},
    "Django": {"role": "Full-featured Python Web Framework", "ecosystem": "Backend development", "related": ["Python", "PostgreSQL", "REST API"]},
    "Flask": {"role": "Lightweight Python Web Framework", "ecosystem": "Backend development", "related": ["Python", "REST API"]},
    "Node.js": {"role": "JavaScript Server Runtime", "ecosystem": "Backend development", "related": ["JavaScript", "Express.js", "TypeScript"]},
    "Express.js": {"role": "Node.js Web Framework", "ecosystem": "Backend development", "related": ["Node.js", "REST API"]},
    "PostgreSQL": {"role": "Relational Database (RDBMS)", "ecosystem": "Databases", "related": ["SQL", "MySQL"]},
    "MySQL": {"role": "Relational Database (RDBMS)", "ecosystem": "Databases", "related": ["SQL", "PostgreSQL"]},
    "MongoDB": {"role": "Document NoSQL Database", "ecosystem": "Databases", "related": ["Node.js", "Express.js"]},
    "Redis": {"role": "In-Memory Cache & Message Broker", "ecosystem": "Databases", "related": ["Celery", "WebSocket"]},
    "Docker": {"role": "Containerization Platform", "ecosystem": "Cloud and DevOps", "related": ["Kubernetes", "CI/CD", "Linux"]},
    "Kubernetes": {"role": "Container Orchestration", "ecosystem": "Cloud and DevOps", "related": ["Docker", "AWS", "Google Cloud"]},
    "Scikit-learn": {"role": "Classical Machine Learning Library", "ecosystem": "AI and Machine Learning", "related": ["Python", "Pandas", "NumPy"]},
    "PyTorch": {"role": "Deep Learning Framework", "ecosystem": "AI and Machine Learning", "related": ["Python", "Machine Learning", "Deep Learning"]},
    "TensorFlow": {"role": "Deep Learning Framework", "ecosystem": "AI and Machine Learning", "related": ["Python", "Keras", "Deep Learning"]},
    "spaCy": {"role": "Industrial NLP Library", "ecosystem": "AI and Machine Learning", "related": ["Python", "Natural Language Processing", "NLTK"]},
    "Pandas": {"role": "Data Manipulation Library", "ecosystem": "Data Science", "related": ["Python", "NumPy", "Exploratory Data Analysis"]},
}

# Related-but-distinct technology clusters (never merged into one skill).
_RELATED_CLUSTERS: Dict[str, List[str]] = {
    "Relational Databases": ["MySQL", "PostgreSQL", "SQLite", "Oracle Database", "Microsoft SQL Server"],
    "Deep Learning Frameworks": ["PyTorch", "TensorFlow", "Keras"],
    "Frontend SPA Frameworks": ["React", "Angular", "Vue.js"],
    "Python Web Frameworks": ["Django", "Flask", "FastAPI"],
    "Cloud Providers": ["AWS", "Microsoft Azure", "Google Cloud"],
    "NLP Libraries": ["spaCy", "NLTK", "Hugging Face"],
}


def _resolve_semantic_category(skill_name: str, base_category: str) -> str:
    if skill_name in _SEMANTIC_DOMAIN_OVERRIDES:
        return _SEMANTIC_DOMAIN_OVERRIDES[skill_name]
    return _BASE_TO_SEMANTIC.get(base_category, "Other technical skills")


def analyze_semantic_skills(parsed_resume: Dict[str, Any]) -> Dict[str, Any]:
    """
    Perform Phase 9.1 semantic skill intelligence on parse_resume() output.
    """
    if not isinstance(parsed_resume, dict) or not parsed_resume:
        raise SemanticSkillError("Parsed resume must be a non-empty dictionary.")

    try:
        base_analysis = analyze_skills(parsed_resume)
    except SkillAnalysisError as err:
        raise SemanticSkillError(str(err)) from err

    # Collect raw alias variations seen in contextual skill_matches
    ctx = parsed_resume.get("contextual_analysis")
    skill_matches = ctx.get("skill_matches", []) if isinstance(ctx, dict) and isinstance(ctx.get("skill_matches"), list) else []
    surface_forms: Dict[str, set] = defaultdict(set)
    for m in skill_matches:
        if isinstance(m, dict) and isinstance(m.get("skill"), str) and isinstance(m.get("matched_text"), str):
            surface_forms[m["skill"].lower()].add(m["matched_text"])

    semantic_skills: List[Dict[str, Any]] = []
    domain_distribution: Dict[str, int] = defaultdict(int)
    skill_relationships: List[Dict[str, Any]] = []
    present_skill_names = {s["skill"] for s in base_analysis.get("skills", [])}

    for item in base_analysis.get("skills", []):
        skill_name = item["skill"]
        sem_cat = _resolve_semantic_category(skill_name, item["category"])
        domain_distribution[sem_cat] += 1

        is_demonstrated = item["status"] in {"both", "demonstrated_only"}
        is_listed = item["status"] in {"both", "listed_only"}

        rel_info = SKILL_RELATIONSHIPS.get(skill_name)
        if rel_info:
            co_occurring = [r for r in rel_info["related"] if r in present_skill_names]
            skill_relationships.append({
                "skill": skill_name,
                "semantic_role": rel_info["role"],
                "ecosystem": rel_info["ecosystem"],
                "related_skills_in_resume": co_occurring,
            })

        semantic_skills.append({
            "skill": skill_name,
            "semantic_category": sem_cat,
            "base_category": item["category"],
            "is_listed": is_listed,
            "is_demonstrated": is_demonstrated,
            "status": item["status"],
            "evidence_quality": item["evidence_quality"],
            "sections": item["sections"],
            "evidence": item["evidence"],
            "observed_aliases": sorted(surface_forms.get(skill_name.lower(), set())),
        })

    # Overlap & redundancy analysis
    naming_variations = [
        {"skill": s["skill"], "observed_forms": s["observed_aliases"]}
        for s in semantic_skills
        if len(s["observed_aliases"]) > 1
        or (len(s["observed_aliases"]) == 1 and s["observed_aliases"][0].lower() != s["skill"].lower())
    ]

    related_distinct_groups = []
    for cluster_name, members in _RELATED_CLUSTERS.items():
        found = [m for m in members if m in present_skill_names]
        if len(found) > 1:
            related_distinct_groups.append({
                "cluster": cluster_name,
                "distinct_technologies": found,
                "note": "Related technologies kept distinct (not merged).",
            })

    unsupported_mentions = sorted(
        set(base_analysis.get("listed_only", []))
        | {s["skill"] for s in semantic_skills if s["status"] == "mentioned_elsewhere"}
    )

    return {
        "total_unique_skills": base_analysis.get("total_unique_skills", 0),
        "skills": semantic_skills,
        "semantic_domain_distribution": dict(sorted(domain_distribution.items())),
        "skill_relationships": skill_relationships,
        "overlap_and_redundancy": {
            "equivalent_naming_variations": naming_variations,
            "related_distinct_technologies": related_distinct_groups,
            "skills_without_usage_evidence": unsupported_mentions,
        },
        "summary": (
            f"Classified {len(semantic_skills)} skill(s) across {len(domain_distribution)} semantic domains; "
            f"mapped {len(skill_relationships)} technology relationship(s) and "
            f"{len(unsupported_mentions)} skill(s) lacking project/experience evidence."
        ),
    }
