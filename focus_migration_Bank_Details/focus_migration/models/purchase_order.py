# -*- coding: utf-8 -*-
import logging

from odoo import api, fields, models
from odoo.exceptions import UserError
_logger = logging.getLogger(__name__)


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    supplier_order = fields.Char('Supplier Order Confirmation')
    prepare_user_id = fields.Many2one('res.users', 'Prepared By', index=True)
    authorise_user_id = fields.Many2one('res.users', 'Authorised By', index=True)
    department_id = fields.Many2one('hr.department', string='Department', help='Department', index=True)
    sales_order_ids = fields.Many2many('sale.order', 'focus_purchase_sale_order_rel', 'purchase_id', 'sale_id',
                                       string='Sales Orders', help='Sales orders to import lines from')
    state = fields.Selection([
        ('draft', 'RFQ'),
        ('sent', 'RFQ Sent'),
        ('to approve', 'To Approve'),
        ('purchase', 'Purchase Order'),
        ('done', 'Locked'),
        ('cancel', 'Cancelled')
    ], string='Status', readonly=True, index=True, copy=False, default='draft', tracking=True)

    @api.onchange('sales_order_ids')
    def _onchange_sales_order_ids(self):
        """Populate PO lines from selected SO lines line by line with remaining qty"""
        if not self.sales_order_ids:
            # Remove all previously imported SO lines if no SO is selected
            self.order_line = [(2, l.id, 0) for l in self.order_line.filtered(lambda l: l.so_id)]
            return

        for so in self.sales_order_ids:
            for so_line in so.order_line.filtered(lambda l: not l.display_type and l.product_id):
                product = so_line.product_id
                so_line_qty = so_line.product_uom_qty or 0.0
                if so_line_qty <= 0:
                    continue

                # --- Find PO lines that came from THIS SO line (line by line) ---
                po_lines = self.env['purchase.order.line'].search([
                    ('so_id', 'in', self.sales_order_ids.ids),  # check all selected SOs
                    ('product_id', '=', product.id),
                    ('order_id.state', '!=', 'cancel'),
                    ('order_id', 'not in', self.ids),  # exclude current PO
                ])

                print('po_lines',po_lines)

                # Calculate how much quantity of THIS line was already used
                used_qty = 0.0
                for po_line in po_lines:
                    if po_line.name == so_line.name:  # match the line individually
                        used_qty += po_line.product_qty

                # Remaining quantity for THIS line
                remaining_qty = so_line_qty - used_qty
                if remaining_qty <= 0:
                    # Remove from current PO if exists
                    existing_line = self.order_line.filtered(
                        lambda l: l.so_id == so and l.product_id == product and l.name == so_line.name
                    )
                    if existing_line:
                        self.order_line = [(2, l.id, 0) for l in existing_line]
                    continue

                # Add or update line in current PO
                existing_line = self.order_line.filtered(
                    lambda l: l.so_id == so and l.product_id == product and l.name == so_line.name
                )
                if existing_line:
                    existing_line.product_qty = remaining_qty
                else:
                    vals = {
                        'product_id': product.id,
                        'name': so_line.name,
                        'product_qty': remaining_qty,
                        'product_uom': so_line.product_uom.id,
                        'price_unit': so_line.price_unit,
                        'date_planned': fields.Datetime.now(),
                        'so_id': so.id,
                    }
                    self.order_line = [(0, 0, vals)]

    def _is_allowed_to_approve(self, user, department=False):
        if ((department and department.manager_id and self.env.user.id == department.manager_id.sudo().user_id.id) or
                (user.has_group('focus_migration.group_msar_gm') and user.id == self.company_id.gm_user_id.id) or
                (user.has_group('focus_migration.group_msar_ceo') and user.id == self.company_id.ceo_user_id.id)):
            return True
        return False

    def button_confirm(self):
        for order in self:
            if order.state not in ['draft', 'sent']:
                continue
            order.order_line._validate_analytic_distribution()
            order._add_supplier_to_product()
            order.write({'state': 'to approve', 'prepare_user_id': self.env.user.id})
            if order.partner_id not in order.message_partner_ids:
                order.message_subscribe([order.partner_id.id])
        return True

    def button_approve(self, force=False):
        for order in self:
            if order._is_allowed_to_approve(self.env.user, order.department_id):
                order.write({'authorise_user_id': self.env.user.id})
                return super(PurchaseOrder, order).button_approve(force=force)
            else:
                raise UserError("You are not allowed to approve this order.")
