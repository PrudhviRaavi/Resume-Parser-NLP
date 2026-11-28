
from pathlib import Path

from modules.nlp.section_detector import detect_sections

text = Path("test_data/sample_resume.txt").read_text(
    encoding="utf-8"
)

sections = detect_sections(text)

for section in sections:
    print("\n" + "=" * 60)
    print("CATEGORY:", section["category"])
    print("HEADING:", section["heading"])
    print("-" * 60)
    print(section["content"][:400])

print("\nTotal sections:", len(sections))
