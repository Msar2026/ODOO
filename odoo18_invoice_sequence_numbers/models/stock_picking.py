
from odoo import  models , fields

class StockPicking(models.Model):
    _inherit = 'stock.picking'

    customer_po =fields.Char(string='Customer Po')
