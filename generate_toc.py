import re

def slugify(text):
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"\s+", "-", text)
    return text

def generate_toc(lines):
    toc = []
    for line in lines:
        match = re.match(r"^(#+)\s+(.*)", line)
        if match:
            level = len(match.group(1))
            title = match.group(2).strip()
            link = slugify(title)
            toc.append(f"{'  ' * (level - 1)}- [{title}](#{link})")
    return "\n".join(toc)

with open("README.md", "r", encoding="utf-8") as f:
    lines = f.readlines()

toc = generate_toc(lines)

print("## Table of Contents\n")
print(toc)
