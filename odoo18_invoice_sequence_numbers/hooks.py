from odoo import api, SUPERUSER_ID

def post_init_hook(cr, registry):
    env = api.Environment(cr, SUPERUSER_ID, {})
    sequence = env['ir.sequence'].search([
        ('code', '=', 'account.move.out_invoice')
    ], limit=1)

    if sequence:
        sequence.write({
            'prefix': '',
            'suffix': '',
            'padding': 6,
        })