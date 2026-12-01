import logging


class _SameLabelFilter(logging.Filter):
    """Descarta solo el aviso de campos con la misma etiqueta."""

    def filter(self, record):
        try:
            return "have the same label" not in record.getMessage()
        except Exception:
            return True


logging.getLogger("odoo.addons.base.models.ir_model").addFilter(_SameLabelFilter())
