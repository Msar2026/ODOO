# -*- coding: utf-8 -*-

from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    focus_code = fields.Char(string='Focus Code', help='Code from Focus system')
    focus_item_description = fields.Text(string='Item Description', help='Item Description from Focus')
    focus_customer_part_no = fields.Char(string='Customer Part No', help='Customer Part Number from Focus')
    focus_base_unit = fields.Char(string='Base Unit', help='Default Base Unit Name from Focus')
    focus_vendor_part_no = fields.Char(string='Vendor Part No', help='Vendor Part Number from Focus')
    focus_stock_no = fields.Char(string='Stock No', help='Stock Number from Focus')
    focus_category = fields.Char(string='Focus Category', help='Category from Focus')
    focus_vendor = fields.Char(string='Focus Vendor', help='Vendor from Focus')
    focus_bin_name = fields.Char(string='Bin Name', help='Bin Name from Focus')
    focus_mfr = fields.Char(string='MFR', help='Manufacturer from Focus')
    focus_serial_no = fields.Char(string='Serial No', help='Serial Number from Focus')
    focus_manufacturer = fields.Char(string='Manufacturer', help='Manufacturer from Focus')
    focus_sub_category = fields.Char(string='Sub Category', help='Sub Category from Focus')
    # Field to store the original Focus record
    focus_original_data = fields.Text(string='Original Focus Data', help='Original data from Focus system')
