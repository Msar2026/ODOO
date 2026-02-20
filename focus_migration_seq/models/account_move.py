# -*- coding: utf-8 -*-
import base64
import qrcode
from io import BytesIO
from odoo import fields, models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _compute_l10n_sa_qr_code_img(self):
        for move in self:
            if move.l10n_sa_qr_code_str:
                qr = qrcode.make(move.l10n_sa_qr_code_str)
                buffer = BytesIO()
                qr.save(buffer, format="PNG")
                move.l10n_sa_qr_code_img = base64.b64encode(buffer.getvalue())
            else:
                move.l10n_sa_qr_code_img = False

    l10n_sa_qr_code_img = fields.Binary(
        "ZATCA QR Code Image",
        compute="_compute_l10n_sa_qr_code_img",
        store=False
    )
    prepare_user_id = fields.Many2one('res.users', 'Prepared By', index=True)
    authorise_user_id = fields.Many2one('res.users', 'Authorised By', index=True)
    department_id = fields.Many2one('hr.department', string='Department', help='Department', index=True)
    customer_po_no = fields.Char(string='Customer PO No', help='Customer Purchase Order Number')
    customer_po_date = fields.Date(string='Customer PO Date', help='Customer Purchase Order Date')
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('to_approve', 'To Approve'),
            ('posted', 'Posted'),
            ('cancel', 'Cancelled'),
        ],
        string='Status',
        required=True,
        readonly=True,
        copy=False,
        tracking=True,
        default='draft',
    )

    def _is_allowed_to_approve(self, user, department=False):
        if ((department and department.manager_id and self.env.user.id == department.manager_id.sudo().user_id.id) or
                user.has_group('focus_migration.group_msar_gm') or
                user.has_group('focus_migration.group_msar_ceo')):
            return True
        return False

    def button_confirm(self):
        for move in self:
            if move.move_type not in ['out_invoice', 'out_refund', 'in_invoice', 'in_refund']:
                return
            if move.state == 'draft':
                move.write({'state': 'to_approve', 'prepare_user_id': self.env.user.id})
            elif move.state == 'to_approve':
                if move._is_allowed_to_approve(self.env.user, move.department_id):
                    move.write({'authorise_user_id': self.env.user.id})
                    move.action_post()
                else:
                    raise UserError("You are not allowed to approve at this stage.")

    def button_send_back(self):
        for move in self:
            if move.state == 'to_approve':
                if not move._is_allowed_to_approve(self.env.user, move.department_id):
                    raise UserError("You are not allowed to send back at this stage.")
                move.write({'state': 'draft'})
