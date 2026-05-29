"""Search the Wiktionary title index, then fetch the first hit."""
import pywiktionary as wikt


def main() -> None:
    titles = wikt.search("pronunciation", limit=5)
    print("hits:", titles)
    if not titles:
        return
    entry = wikt.get_word(titles[0], "English")
    if entry:
        print(f"\n{entry.title} ({entry.language}) — IPA: {entry.ipa}")


if __name__ == "__main__":
    main()
