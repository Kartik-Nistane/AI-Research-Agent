from __future__ import annotations

import streamlit.web.bootstrap


def main() -> None:
    streamlit.web.bootstrap.run(
        "app.py",
        command_line="streamlit run app.py",
        args=[],
        is_hello=False,
    )


if __name__ == "__main__":
    main()
