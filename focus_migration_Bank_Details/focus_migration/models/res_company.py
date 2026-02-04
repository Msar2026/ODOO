# -*- coding: utf-8 -*-

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    fax = fields.Char(string='Fax', help='Fax number')
    po_box = fields.Char(string='P.O. Box', help='PO BOX')
    arabic_name = fields.Char(string='Arabic Name', help='Company name in Arabic')
    arabic_street = fields.Char(string='Arabic Street Name', help='Company street  in Arabic')
    arabic_city = fields.Char(string='Arabic City Name', help='Company street  in Arabic')
    district = fields.Char("District")
    district_ar = fields.Char("District (Arabic)")
    cr_number = fields.Char(string='C.R. No.', help='Commercial Registration Number')
    cc_number = fields.Char(string='C.C No.', help='Chambers Certificate Number')
    gm_user_id = fields.Many2one('res.users', 'General Manager', index=True)
    ceo_user_id = fields.Many2one('res.users', 'CEO', index=True)

    # Bank details
    bank_name = fields.Char(string='Bank Name', help='Bank name')
    bank_branch = fields.Char(string='Bank Branch', help='Bank branch name')
    bank_branch_arabic = fields.Char(string='Bank Branch (Arabic)', help='Bank branch name in Arabic')
    bank_swift = fields.Char(string='Swift Code', help='Bank SWIFT code')
    bank_account_no = fields.Char(string='Account No', help='Bank account number')
    bank_iban = fields.Char(string='IBAN', help='International Bank Account Number')


class ResCurrency(models.Model):
    _inherit = 'res.currency'

    def _get_symbol(self):
        res = super(ResCurrency, self)._get_symbol()
        if self.name == 'SAR':
            return '\ue900'  # Unicode for the SAR symbol in your custom font
        return res
