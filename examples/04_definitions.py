"""Print the part-of-speech blocks and definitions for a word."""
import pywiktionary as wikt


def main() -> None:
    en = wikt.get_word("run", "English")
    if en is None:
        print("not found")
        return
    for sense in en.senses:
        print(f"== {sense.pos} ==")
        for i, definition in enumerate(sense.definitions, 1):
            print(f"  {i}. {definition}")
        print()


if __name__ == "__main__":
    main()
