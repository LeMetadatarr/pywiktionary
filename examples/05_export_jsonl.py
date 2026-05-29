"""Export the pronunciations dataset config for a few words to JSONL."""
import pywiktionary as wikt
from pywiktionary import dataset


def main() -> None:
    words = []
    for title in ("water", "fire", "house"):
        w = wikt.get_page(title)
        if w is not None:
            words.append(w)

    n = dataset.export_jsonl(words, "pronunciations.jsonl", "pronunciations")
    print(f"wrote {n} pronunciation rows to pronunciations.jsonl")


if __name__ == "__main__":
    main()
