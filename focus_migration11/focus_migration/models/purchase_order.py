# -*- coding: utf-8 -*-

from odoo import fields, models
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    supplier_order = fields.Char('Supplier Order Confirmation')
    prepare_user_id = fields.Many2one('res.users', 'Prepared By', index=True)
    authorise_user_id = fields.Many2one('res.users', 'Authorised By', index=True)
    department_id = fields.Many2one('hr.department', string='Department', help='Department', index=True)
    state = fields.Selection([
        ('draft', 'RFQ'),
        ('sent', 'RFQ Sent'),
        ('to approve', 'To Approve'),
        ('purchase', 'Purchase Order'),
        ('done', 'Locked'),
        ('cancel', 'Cancelled')
    ], string='Status', readonly=True, index=True, copy=False, default='draft', tracking=True)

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
