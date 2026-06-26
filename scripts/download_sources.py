from src.rag.loaders import SourceDownloadError, download_source, load_sources


def main() -> None:
    sources = load_sources()
    failures = []

    for source in sources:
        print(f"Downloading: {source['title']}")
        try:
            path = download_source(source)
            print(f"  -> {path}")
        except SourceDownloadError as exc:
            print(f"  !! skipped: {exc}")
            failures.append(source["id"])
        except Exception as exc:
            print(f"  !! skipped: {exc}")
            failures.append(source["id"])

    if failures:
        print("\nCompleted with skipped sources:")
        for source_id in failures:
            print(f"  - {source_id}")
        print("You can still ingest the successfully downloaded sources.")
    else:
        print("Done.")


if __name__ == "__main__":
    main()
