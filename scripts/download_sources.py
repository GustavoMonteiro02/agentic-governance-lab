from src.rag.loaders import download_source, load_sources


def main() -> None:
    sources = load_sources()

    for source in sources:
        print(f"Downloading: {source['title']}")
        path = download_source(source)
        print(f"  -> {path}")

    print("Done.")


if __name__ == "__main__":
    main()
