from odoo import SUPERUSER_ID, api

from odoo.addons.fodimaq_no_rental_period.hooks import clean_existing


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    clean_existing(env)
