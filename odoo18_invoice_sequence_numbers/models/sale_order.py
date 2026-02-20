from odoo import models, fields, api


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    narration = fields.Text(string='Narration')

    @api.model
    def create(self, vals):
        order = super().create(vals)
        if order.state == 'draft' and order.name:
            # Replace / and S with nothing or Q as needed
            order.name = order.name.replace('/', '')  # remove /
            order.name = order.name.replace('S', 'Q')  # replace S with Q
        return order

    def action_confirm(self):
        res = super().action_confirm()  # confirm the sale order normally

        # Update pickings created from this sale order
        for order in self:
            if order.customer_po_number:
                for picking in order.picking_ids:
                    picking.customer_po = order.customer_po_number
            if order.name:
                # Replace first 'Q' back to 'S' on confirmation
                order.name = order.name.replace('Q', 'S', 1)

        return res
