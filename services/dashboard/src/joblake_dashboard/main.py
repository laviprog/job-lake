from joblake_common import configure_logging

from joblake_dashboard.config import settings


def main() -> None:
    configure_logging("joblake_dashboard", settings)


if __name__ == "__main__":
    main()
