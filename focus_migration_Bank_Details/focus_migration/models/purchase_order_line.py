# -*- coding: utf-8 -*-

from odoo import fields, models ,api


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    so_id = fields.Many2one('sale.order', string='Source Sale Order', 
                            help='Sale order from which this line was imported', 
                            index=True, readonly=True)

    @api.onchange('price_unit')
    def _onchange_price_unit_warning(self):
        """Warn if the new unit price is higher than the original SO line price"""
        for line in self:
            if line.so_id and line.product_id:
                # Find the matching SO line
                so_line = line.so_id.order_line.filtered(
                    lambda l: l.product_id == line.product_id and not l.display_type
                )
                if so_line and line.price_unit > so_line.price_unit:
                    return {
                        'warning': {
                            'title': "Price Warning",
                            'message': f"The unit price ({line.price_unit}) is higher than the original SO price ({so_line.price_unit}). Are you sure you want to proceed?",
                        }
                    }

