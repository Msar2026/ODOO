# -*- coding: utf-8 -*-

from odoo import fields, models , api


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

    vendor_part_number = fields.Char(
        string="Vendor Part Number",
        compute='_compute_vendor_part_number',
        inverse='_inverse_vendor_part_number',
        store=True
    )
    customer_part_number = fields.Char(
        string="Customer Part Number",
        compute='_compute_customer_part_number',
        inverse='_inverse_customer_part_number',
        store=True
    )

    @api.depends('default_code')
    def _compute_vendor_part_number(self):
        for product in self:
            # if not manually edited, take default_code
            if not product.vendor_part_number:
                product.vendor_part_number = product.default_code

    def _inverse_vendor_part_number(self):
        # editable: keeps the value in the field itself
        pass  # nothing extra needed if we just allow editing the field

    @api.depends('default_code')
    def _compute_customer_part_number(self):
        for product in self:
            if not product.customer_part_number:
                product.customer_part_number = product.default_code

    def _inverse_customer_part_number(self):
        # editable: keeps the value in the field itself
        pass


