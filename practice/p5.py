docs_meta = {
    "source": "XXX.pdf",
    "page":3,
    "level":"L1"
}


docs_meta["new_items"] = "itemnew"

for key, value in docs_meta.items():
    print(key, "<->", value)