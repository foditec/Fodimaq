import logging

from .tools import strip_invoice_periods, strip_rental_period

_logger = logging.getLogger(__name__)


def _clean(cr, table, query, func):
    cr.execute(query)
    count = 0
    for rec_id, name in cr.fetchall():
        cleaned = func(name)
        if cleaned != name:
            cr.execute(f"UPDATE {table} SET name = %s WHERE id = %s", (cleaned, rec_id))
            count += 1
    _logger.info("fodimaq_no_rental_period: %s líneas limpiadas en %s", count, table)


def clean_existing(env):
    """Limpia líneas de orden existentes y líneas de facturas en BORRADOR
    que vienen de órdenes. Las facturas validadas no se tocan."""
    cr = env.cr
    _clean(
        cr, "sale_order_line",
        "SELECT id, name FROM sale_order_line WHERE name LIKE '%%/%%/%%'",
        strip_rental_period,
    )
    _clean(
        cr, "account_move_line",
        """
        SELECT aml.id, aml.name FROM account_move_line aml
        JOIN account_move am ON am.id = aml.move_id
        WHERE am.state = 'draft' AND aml.name LIKE '%%/%%/%%'
          AND EXISTS (SELECT 1 FROM sale_order_line_invoice_rel r
                      WHERE r.invoice_line_id = aml.id)
        """,
        strip_invoice_periods,
    )
    env.invalidate_all()


def post_init_hook(env):
    clean_existing(env)
