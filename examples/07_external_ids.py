"""Convert a Wiktionary entry into a flat dict of wiktionary_-namespaced IDs."""
import pywiktionary as wikt
from pywiktionary import entry_to_extra, id_from_url


def main() -> None:
    en = wikt.get_word("water", "English")
    if en is None:
        print("not found")
        return
    extra = entry_to_extra(en)
    for key, value in extra.items():
        print(f"{key}: {value}")

    print()
    print("id_from_url:",
          id_from_url("https://en.wiktionary.org/wiki/water#Spanish"))


if __name__ == "__main__":
    main()
