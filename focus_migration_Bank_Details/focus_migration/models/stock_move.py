# -*- coding: utf-8 -*-

from odoo import api, fields, models


class StockMove(models.Model):
    _inherit = 'stock.move'

    @api.depends('sale_line_id')
    def get_line_number(self):
        for line in self:
            line.so_line_number = line.sale_line_id and str(line.sale_line_id.line_number) or '-'

    so_line_number = fields.Char('SO Sr.No', compute='get_line_number', store=True)

