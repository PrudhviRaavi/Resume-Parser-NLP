
"""
Curated education dictionary for resume parsing.

Maps standard degree names to common abbreviations and variations.
"""

DEGREE_DICTIONARY = {
    "Bachelor of Technology": [
        "B.Tech",
        "BTech",
        "Bachelor of Technology",
    ],
    "Bachelor of Engineering": [
        "B.E.",
        "BE",
        "Bachelor of Engineering",
    ],
    "Bachelor of Science": [
        "B.Sc",
        "BSc",
        "B.S.",
        "BS",
        "Bachelor of Science",
    ],
    "Bachelor of Arts": [
        "B.A.",
        "BA",
        "Bachelor of Arts",
    ],
    "Bachelor of Commerce": [
        "B.Com",
        "BCom",
        "Bachelor of Commerce",
    ],
    "Bachelor of Computer Applications": [
        "BCA",
        "Bachelor of Computer Applications",
    ],
    "Bachelor of Business Administration": [
        "BBA",
        "Bachelor of Business Administration",
    ],
    "Master of Technology": [
        "M.Tech",
        "MTech",
        "Master of Technology",
    ],
    "Master of Engineering": [
        "M.E.",
        "ME",
        "Master of Engineering",
    ],
    "Master of Science": [
        "M.Sc",
        "MSc",
        "M.S.",
        "MS",
        "Master of Science",
    ],
    "Master of Arts": [
        "M.A.",
        "MA",
        "Master of Arts",
    ],
    "Master of Business Administration": [
        "MBA",
        "Master of Business Administration",
    ],
    "Master of Computer Applications": [
        "MCA",
        "Master of Computer Applications",
    ],
    "Doctor of Philosophy": [
        "Ph.D",
        "PhD",
        "Doctor of Philosophy",
    ],
    "Diploma": [
        "Diploma",
        "Polytechnic Diploma",
    ],
    "Higher Secondary Certificate": [
        "HSC",
        "Higher Secondary",
        "12th Standard",
        "Class XII",
        "Class 12",
    ],
    "Secondary School Certificate": [
        "SSC",
        "10th Standard",
        "Class X",
        "Class 10",
        "Secondary School",
    ],
}

INSTITUTION_KEYWORDS = [
    "university",
    "college",
    "institute",
    "school",
    "academy",
    "polytechnic",
    "vidyapeetham",
    "vidyapeeth",
    "vishwavidyalaya",
    "universität",
    "université",
    "universite",
    "hochschule",
]

SCORE_LABELS = [
    "CGPA",
    "GPA",
    "Percentage",
    "Percent",
    "Aggregate",
    "Marks",
]
