from joblake_common import configure_logging

from joblake_collector.config import settings


def main() -> None:
    configure_logging("joblake_collector", settings)


if __name__ == "__main__":
    main()
