# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.exceptions import UserError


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
        """Auto-populate purchase order lines from selected sales orders"""
        if not self.sales_order_ids:
            lines_to_remove = self.order_line.filtered(lambda l: l.so_id)
            commands = [(2, line.id, 0) for line in lines_to_remove]
            if commands:
                self.order_line = commands
            return

        current_sos = set()
        for so in self.sales_order_ids:
            if isinstance(so.id, int):
                current_sos.add(so.id)
            elif hasattr(so.id, 'origin'):
                current_sos.add(so.id.origin)

        existing_so_ids = set()
        for line in self.order_line:
            if line.so_id:
                if isinstance(line.so_id.id, int):
                    existing_so_ids.add(line.so_id.id)
                elif hasattr(line.so_id.id, 'origin'):
                    existing_so_ids.add(line.so_id.id.origin)

        removed_so_ids = existing_so_ids - current_sos
        if removed_so_ids:
            lines_to_remove = self.order_line.filtered(
                lambda l: l.so_id and (
                    (isinstance(l.so_id.id, int) and l.so_id.id in removed_so_ids) or
                    (hasattr(l.so_id.id, 'origin') and l.so_id.id.origin in removed_so_ids)
                )
            )
            commands = [(2, line.id, 0) for line in lines_to_remove]
            if commands:
                self.order_line = commands

        added_so_ids = current_sos - existing_so_ids
        if added_so_ids:
            for so in self.sales_order_ids:
                so_id = so.id.origin if hasattr(so.id, 'origin') else so.id
                if so_id in added_so_ids:
                    for so_line in so.order_line.filtered(lambda l: not l.display_type and l.product_id):
                        line_vals = {
                            'product_id': so_line.product_id.id,
                            'name': so_line.name,
                            'product_qty': so_line.product_uom_qty,
                            'product_uom': so_line.product_uom.id,
                            'price_unit': so_line.price_unit,
                            'date_planned': fields.Datetime.now(),
                            'so_id': so_id,
                        }
                        self.order_line = [(0, 0, line_vals)]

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
