"""Crawl a small word list and write both dataset configs + a manifest."""
from pywiktionary import dataset


def main() -> None:
    titles = ["water", "fire", "earth", "agua", "fogo"]
    counts = dataset.build_corpus("corpus", titles, delay=1.0)
    print("corpus/ written:", counts)


if __name__ == "__main__":
    main()
