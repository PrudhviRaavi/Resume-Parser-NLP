
from modules.personal_info_extractor import (
    extract_name,
    extract_email,
    extract_phone,
    extract_linkedin,
    extract_github,
    extract_personal_information
)


# =========================================================
# SAMPLE RESUME
# =========================================================

sample_resume = """
JOHN SMITH

Python Developer

Email: john.smith@example.com
Phone: +91 9876543210

LinkedIn: https://www.linkedin.com/in/john-smith
GitHub: https://github.com/johnsmith

SUMMARY

Python developer with 3 years of experience.
"""


# =========================================================
# TEST 1: NAME
# =========================================================

print("\n========== TEST 1: NAME EXTRACTION ==========")

name = extract_name(sample_resume)

assert name == "JOHN SMITH"

print("Extracted name:", name)
print("Name extraction: PASSED")


# =========================================================
# TEST 2: EMAIL
# =========================================================

print("\n========== TEST 2: EMAIL EXTRACTION ==========")

email = extract_email(sample_resume)

assert email == "john.smith@example.com"

print("Extracted email:", email)
print("Email extraction: PASSED")


# =========================================================
# TEST 3: PHONE
# =========================================================

print("\n========== TEST 3: PHONE EXTRACTION ==========")

phone = extract_phone(sample_resume)

assert phone is not None
assert "9876543210" in phone

print("Extracted phone:", phone)
print("Phone extraction: PASSED")


# =========================================================
# TEST 4: LINKEDIN
# =========================================================

print("\n========== TEST 4: LINKEDIN EXTRACTION ==========")

linkedin = extract_linkedin(sample_resume)

assert linkedin is not None
assert "linkedin.com/in/john-smith" in linkedin

print("Extracted LinkedIn:", linkedin)
print("LinkedIn extraction: PASSED")


# =========================================================
# TEST 5: GITHUB
# =========================================================

print("\n========== TEST 5: GITHUB EXTRACTION ==========")

github = extract_github(sample_resume)

assert github is not None
assert "github.com/johnsmith" in github

print("Extracted GitHub:", github)
print("GitHub extraction: PASSED")


# =========================================================
# TEST 6: COMPLETE EXTRACTION
# =========================================================

print("\n========== TEST 6: COMPLETE EXTRACTION ==========")

information = extract_personal_information(sample_resume)

for key, value in information.items():
    print(f"{key}: {value}")

assert information["name"] == "JOHN SMITH"
assert information["email"] == "john.smith@example.com"
assert information["linkedin"] is not None
assert information["github"] is not None

print("Complete extraction: PASSED")


# =========================================================
# TEST 7: MISSING INFORMATION
# =========================================================

print("\n========== TEST 7: MISSING INFORMATION ==========")

minimal_resume = """
ALEX JOHNSON

Software Developer
Experienced in Python and SQL.
"""

information = extract_personal_information(minimal_resume)

assert information["name"] == "ALEX JOHNSON"
assert information["email"] is None
assert information["linkedin"] is None
assert information["github"] is None

print("Missing information handling: PASSED")


# =========================================================
# TEST 8: EMPTY INPUT
# =========================================================

print("\n========== TEST 8: EMPTY INPUT ==========")

try:
    extract_personal_information("")

    raise AssertionError("Empty input should have failed.")

except ValueError:
    print("Empty input validation: PASSED")


# =========================================================
# TEST 9: UNICODE & INTERNATIONAL NAMES + FALSE POSITIVES
# =========================================================

print("\n========== TEST 9: UNICODE & INTERNATIONAL NAMES ==========")

for accented_name in ("Élodie Laurent", "François Müller", "José María García", "Łukasz Kowalski"):
    sample = f"{accented_name}\ncontact@example.eu\nPROFESSIONAL SUMMARY\nSoftware Engineer."
    assert extract_name(sample) == accented_name

# Headings, organizations, and job titles must NOT be extracted as names
non_name_resume = """
PROFESSIONAL SUMMARY
TechNova Systems
Senior Software Engineer
contact@example.com
"""
assert extract_name(non_name_resume) is None

print("Unicode names & false-positive rejection: PASSED")


print("\n==========================================")
print("ALL PERSONAL INFORMATION TESTS COMPLETED!")
print("==========================================")
