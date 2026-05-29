"""Configure the transport: a shared client, plus an Internet-Archive fetch."""
import pywiktionary as wikt


def main() -> None:
    # one Transport shared across calls (reuses the session)
    t = wikt.Transport(mode="requests")
    en = wikt.get_word("water", "English", transport=t)
    print("via requests:", en.ipa[:3] if en else None)

    # force the Internet Archive snapshot
    client = wikt.Wiktionary(wayback=True)
    print("resolved mode:", client.transport._resolved_mode())
    archived = client.get_word("water", "English")
    print("via wayback:", archived.ipa[:3] if archived else None)


if __name__ == "__main__":
    main()
