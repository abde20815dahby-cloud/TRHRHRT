import logging
import traceback
from tkinter import messagebox

from gui.wizard_app import GpsTBCWizardApp

logging.basicConfig(
    filename="app_errors.log",
    level=logging.ERROR,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


def global_exception_handler(exc_type, exc_value, exc_traceback):
    """Log uncaught exceptions and show a single user-facing dialog."""
    error_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
    logging.error("Uncaught Exception:\n%s", error_msg)
    messagebox.showerror(
        "Erreur Critique",
        "Une erreur inattendue s'est produite.\nDétails enregistrés dans 'app_errors.log'.\n\n"
        f"Erreur: {exc_value}",
    )


if __name__ == "__main__":
    app = GpsTBCWizardApp()
    app.report_callback_exception = global_exception_handler
    app.mainloop()
