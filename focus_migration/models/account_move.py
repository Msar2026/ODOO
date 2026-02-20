# -*- coding: utf-8 -*-
import base64
import qrcode
from io import BytesIO
from odoo import fields, models, api
from odoo.exceptions import UserError


class AccountAccount(models.Model):
    _inherit = 'account.account'

    bank_name = fields.Char('Bank Name')
    account_number = fields.Char('Account Number')
    iban_number = fields.Char('IBAN Number')
    swift_code = fields.Char('Swift Code')
    bank_country = fields.Char('Bank Country')
    is_bank = fields.Boolean(store=True, string="Is Bank")


class AccountMove(models.Model):
    _inherit = 'account.move'

    bank_name = fields.Char('Bank Name', compute='_compute_bank_info', store=True)
    account_number = fields.Char('Account Number', compute='_compute_bank_info', store=True)
    iban_number = fields.Char('IBAN', compute='_compute_bank_info', store=True)
    swift_code = fields.Char('Swift Code', compute='_compute_bank_info', store=True)
    bank_country = fields.Char('Bank Country', compute='_compute_bank_info', store=True)

    invoice_datetime = fields.Datetime(string='Invoice Date', store=True)


    # New datetime field for delivery date
    delivery_datetime = fields.Datetime(
        string="Delivery Date & Time",
        default=fields.Datetime.now,
        help="Delivery date with time"
    )

    @api.depends('currency_id')
    def _compute_bank_info(self):
        for move in self:
            # Find bank account that matches currency
            bank_account = self.env['account.account'].search([
                ('currency_id', '=', move.currency_id.id),
                ('is_bank', '=', True),
            ], limit=1)

            if bank_account:
                move.bank_name = bank_account.name
                move.account_number = bank_account.account_number
                move.iban_number = bank_account.iban_number
                move.swift_code = bank_account.swift_code
                move.bank_country = bank_account.bank_country
            else:
                move.bank_name = False
                move.account_number = False
                move.iban_number = False
                move.swift_code = False
                move.bank_country = False

    def get_zatca_qr_code_image(self):
        print('ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff')
        """Generate ZATCA QR code image (base64) from l10n_sa_qr_code_str"""
        self.ensure_one()
        if not self.l10n_sa_qr_code_str:
            return False

        qr = qrcode.QRCode(box_size=3, border=2)
        qr.add_data(self.l10n_sa_qr_code_str)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")

        buf = BytesIO()
        img.save(buf, format="PNG")
        print('dddddddddddddddddddddddddddddddddddddd',img)
        return base64.b64encode(buf.getvalue()).decode()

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
