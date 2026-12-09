"""WINPULSE v2 entrypoint with visible startup diagnostics.

The previous application is preserved in legacy modules.
"""
try:
    from winpulse.app_main import *  # noqa: F401,F403
except Exception as exc:
    # Streamlit Cloud can otherwise leave a blank page when an import or
    # top-level application error occurs. Render the real exception instead.
    import streamlit as st

    st.error("WINPULSE non è riuscita ad avviarsi correttamente.")
    st.warning("Dettaglio tecnico dell'errore di avvio:")
    st.exception(exc)
