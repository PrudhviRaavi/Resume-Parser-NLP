
from data.experience_dictionary import (
    EXPERIENCE_SECTION_HEADINGS,
)
from data.project_dictionary import (
    PROJECT_SECTION_HEADINGS,
)
from data.certification_dictionary import (
    CERTIFICATION_SECTION_HEADINGS,
    ACHIEVEMENT_SECTION_HEADINGS,
)


# Central registry of resume section headings.
# Keys are the standardized section categories.
# Values contain common heading variations.

SECTION_HEADINGS = {
    "personal_info": [
        "personal information",
        "personal details",
        "contact information",
        "contact details",
        "contact",
        "profile details",
    ],

    "summary": [
        "summary",
        "professional summary",
        "profile summary",
        "career summary",
        "executive summary",
        "about me",
        "professional profile",
        "career snapshot",
    ],

    "objective": [
        "objective",
        "career objective",
        "career goals",
        "professional objective",
    ],

    "skills": [
        "skills",
        "technical skills",
        "key skills",
        "core skills",
        "core competencies",
        "technical competencies",
        "areas of expertise",
        "technologies",
        "tools and technologies",
    ],

    "education": [
        "education",
        "educational background",
        "educational qualifications",
        "academic background",
        "academic qualifications",
        "academic credentials",
        "academic history",
        "academics",
        "qualification",
        "qualifications",
    ],

    "experience": list(dict.fromkeys([
        heading
        for heading in EXPERIENCE_SECTION_HEADINGS
        if heading not in {"internship experience", "internships"}
    ] + [
        "professional background",
        "employment",
        "employment experience",
        "career experience",
        "industry experience",
    ])),

    "internships": [
        "internship",
        "internships",
        "internship experience",
        "internship history",
        "industrial training",
        "industry training",
        "training experience",
    ],

    "projects": list(dict.fromkeys([
        *PROJECT_SECTION_HEADINGS,
        "selected technical work",
        "technical work",
        "research projects",
        "research and projects",
        "projects and research",
        "notable builds",
        "key builds",
    ])),

    "certifications": list(dict.fromkeys([
        *CERTIFICATION_SECTION_HEADINGS,
        "credentials",
        "certifications & licenses",
        "certifications and licenses",
        "professional development",
        "courses",
        "relevant courses",
        "training",
        "licenses",
    ])),

    "achievements": list(dict.fromkeys([
        *ACHIEVEMENT_SECTION_HEADINGS,
        "leadership and achievements",
        "leadership achievements",
        "extracurricular achievements",
        "extracurricular activities",
        "accomplishments and awards",
        "honors and recognition",
    ])),

    "publications": [
        "publications",
        "research publications",
        "research papers",
        "papers published",
        "academic publications",
    ],

    "volunteering": [
        "volunteering",
        "volunteer experience",
        "volunteer work",
        "community involvement",
        "social work",
    ],

    "languages": [
        "languages",
        "language skills",
        "language proficiency",
        "known languages",
    ],

    "interests": [
        "interests",
        "personal interests",
        "hobbies",
        "hobbies and interests",
    ],

    "references": [
        "references",
        "professional references",
        "referees",
    ],

    "declaration": [
        "declaration",
        "self declaration",
    ],
}


# Reverse lookup: normalized heading -> standard category.
# Duplicate headings across categories are reported rather than
# silently assigned to the first category.

HEADING_TO_CATEGORY = {}

for category, headings in SECTION_HEADINGS.items():
    for heading in headings:
        normalized = heading.strip().lower()

        if normalized in HEADING_TO_CATEGORY:
            existing_category = HEADING_TO_CATEGORY[normalized]

            if existing_category != category:
                raise ValueError(
                    f"Duplicate section heading {normalized!r} "
                    f"found in categories {existing_category!r} "
                    f"and {category!r}."
                )

        HEADING_TO_CATEGORY[normalized] = category


# Categories that existing extractors may treat as boundaries.

SECTION_CATEGORIES = list(SECTION_HEADINGS.keys())
