# -*- coding: utf-8 -*-

from odoo import fields, models


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    so_id = fields.Many2one('sale.order', string='Source Sale Order', 
                            help='Sale order from which this line was imported', 
                            index=True, readonly=True)

