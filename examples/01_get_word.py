"""Fetch one language section of a word and print its pronunciation data."""
import pywiktionary as wikt


def main() -> None:
    en = wikt.get_word("water", "English")
    if en is None:
        print("no English entry for 'water'")
        return
    print(en.title, "/", en.language)
    print("url:", en.url)
    print("IPA:")
    for p in en.pronunciations:
        kind = "phonemic" if p.phonemic else "phonetic"
        print(f"  {p.ipa}  ({kind}, accent={p.accent})")
    print("audio:")
    for a in en.audio:
        print(f"  {a.accent}: {a.url}")
    print("parts of speech:", en.pos)
    print("first definition:", en.definitions[0] if en.definitions else None)
    print("etymology:", en.etymology)


if __name__ == "__main__":
    main()
