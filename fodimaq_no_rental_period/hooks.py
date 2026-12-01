import logging

from .tools import strip_rental_period

_logger = logging.getLogger(__name__)


def clean_existing(env):
    """Limpia el período de alquiler en líneas de orden existentes y en
    líneas de facturas en BORRADOR. Las facturas validadas no se tocan."""
    cr = env.cr
    queries = {
        "sale_order_line": "SELECT id, name FROM sale_order_line WHERE name LIKE '%%/%%/%%'",
        "account_move_line": """
            SELECT aml.id, aml.name FROM account_move_line aml
            JOIN account_move am ON am.id = aml.move_id
            WHERE am.state = 'draft' AND aml.name LIKE '%%/%%/%%'
        """,
    }
    for table, query in queries.items():
        cr.execute(query)
        count = 0
        for rec_id, name in cr.fetchall():
            cleaned = strip_rental_period(name)
            if cleaned != name:
                cr.execute(f"UPDATE {table} SET name = %s WHERE id = %s", (cleaned, rec_id))
                count += 1
        _logger.info("fodimaq_no_rental_period: %s líneas limpiadas en %s", count, table)
    env.invalidate_all()


def post_init_hook(env):
    clean_existing(env)
