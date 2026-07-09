from joblake_common import configure_logging

from joblake_agent.config import settings


def main() -> None:
    configure_logging("joblake_agent", settings)


if __name__ == "__main__":
    main()
