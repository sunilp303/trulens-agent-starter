"""Launch the TruLens dashboard against the configured DB."""

from __future__ import annotations

from trulens.core.database.connector.default import DefaultDBConnector
from trulens.core.session import TruSession
from trulens.dashboard import run_dashboard

from .config import load_config


def main() -> None:
    cfg = load_config()
    session = TruSession(connector=DefaultDBConnector(database_url=cfg.db_url))
    run_dashboard(session=session, port=cfg.dashboard_port)


if __name__ == "__main__":
    main()
