# -*- coding: utf-8 -*-

from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    # Focus specific fields
    focus_code = fields.Char(string='Focus Code', help='Code from Focus system')
    focus_vendor_id = fields.Char(string='Vendor ID', help='Vendor ID from Focus')
    focus_original_vat = fields.Char(string='Original TRN/VAT', help='Original TRN/VAT from Focus before formatting')

    # Arabic fields
    arabic_name = fields.Char(string='Arabic Name', help='Partner name in Arabic')
    arabic_street = fields.Char(string='Arabic Address', help='Street address in Arabic')
    po_box = fields.Char(string='P.O. Box', help='Post Office Box number')
    district = fields.Char("District")
    district_ar = fields.Char("District (Arabic)")
    city_ar = fields.Char("City (Arabic)")
    country_ar = fields.Char("City (Arabic)")


    # Field to identify the customer type
    focus_partner_type = fields.Selection([
        ('ar_local', 'Account Receivables - Local'),
        ('ar_external', 'Account Receivables - External'),
        ('ap_local', 'Account Payables - Local'),
        ('ap_external', 'Account Payables - External'),
    ], string='Focus Partner Type', help='Type of partner in Focus system')

    # Field to store the original Focus record
    focus_original_data = fields.Text(string='Original Focus Data', help='Original data from Focus system')
