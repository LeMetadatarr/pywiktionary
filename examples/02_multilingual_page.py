"""Fetch every language section on a page and list each one's IPA."""
import pywiktionary as wikt


def main() -> None:
    word = wikt.get_page("water")
    if word is None:
        print("page not found")
        return
    print(f"'{word.title}' has {len(word.languages)} language sections:")
    for entry in word.entries:
        ipa = ", ".join(entry.ipa) or "(no IPA template)"
        print(f"  {entry.language:20s} {ipa}")


if __name__ == "__main__":
    main()
