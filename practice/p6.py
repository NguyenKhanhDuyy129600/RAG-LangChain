from pathlib import Path

folder = Path("data/raw")
file_path = list(folder.glob("*.*"))
path = Path("practice/README.md")
with open(path, encoding="utf-8") as file:
    line = file.readlines()
print(line[:5])