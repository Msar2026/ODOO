# -*- coding: utf-8 -*-

from odoo.http import request
from odoo import fields, models, api, _
from odoo.exceptions import UserError

SALE_ORDER_STATE = [
    ('draft', "Quotation"),
    ('sent', "Quotation Sent"),
    ('to_approve', "To Approve"),
    ('sale', "Sales Order"),
    ('cancel', "Cancelled"),
]


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    @api.depends('state')
    def _compute_type_name(self):
        for record in self:
            if record.state in ('draft', 'sent', 'cancel', 'to_approve'):
                record.type_name = _("Quotation")
            else:
                record.type_name = _("Sales Order")

    work_type = fields.Selection([('trading', 'Trading'), ('service', 'Service')], 'Work Type', index=True)
    prepare_user_id = fields.Many2one('res.users', 'Prepared By', index=True)
    authorise_user_id = fields.Many2one('res.users', 'Authorised By', index=True)
    department_id = fields.Many2one('hr.department', string='Department', help='Department', index=True)
    customer_po_number = fields.Char('Customer PO', copy=False)
    customer_email = fields.Char('Customer Email', copy=False)
    customer_phone = fields.Char('Customer Phone', copy=False)
    purchasing_manager_id = fields.Many2one('res.partner', 'Purchasing Manager', index=True, copy=False)
    pm_phone = fields.Char('Purchasing Manager Contact', copy=False)
    # final_recipient_id = fields.Many2one('res.partner', 'Final Recipient', index=True, copy=False)
    final_recipient= fields.Char( 'End User', index=True, copy=False)
    state = fields.Selection(
        selection=SALE_ORDER_STATE,
        string="Status",
        readonly=True, copy=False, index=True,
        tracking=3,
        default='draft')

    @api.onchange('partner_id')
    def _fetch_partner_details(self):
        self.customer_email = False
        self.customer_phone = False
        if self.partner_id:
            self.customer_email = self.partner_id.email
            self.customer_phone = self.partner_id.phone

    @api.onchange('purchasing_manager_id')
    def _fetch_purchasing_manager_details(self):
        self.pm_phone = False
        if self.purchasing_manager_id:
            self.pm_phone = self.purchasing_manager_id.phone

    def _update_order_line_info(self, product_id, quantity, **kwargs):
        """ Update sale order line information for a given product or create a
        new one if none exists yet.
        :param int product_id: The product, as a `product.product` id.
        :return: The unit price of the product, based on the pricelist of the
                 sale order and the quantity selected.
        :rtype: float
        """
        request.update_context(catalog_skip_tracking=True)
        sol = self.order_line.filtered(lambda line: line.product_id.id == product_id)
        if sol:
            if quantity != 0:
                sol.product_uom_qty = quantity
            elif self.state in ['draft', 'sent', 'to_approve']:
                price_unit = self.pricelist_id._get_product_price(
                    product=sol.product_id,
                    quantity=1.0,
                    currency=self.currency_id,
                    date=self.date_order,
                    **kwargs,
                )
                sol.unlink()
                return price_unit
            else:
                sol.product_uom_qty = 0
        elif quantity > 0:
            sol = self.env['sale.order.line'].create({
                'order_id': self.id,
                'product_id': product_id,
                'product_uom_qty': quantity,
                'sequence': ((self.order_line and self.order_line[-1].sequence + 1) or 10),  # put it at the end of the order
            })
        return sol.price_unit * (1-(sol.discount or 0.0)/100.0)

    def _confirmation_error_message(self):
        """ Return whether order can be confirmed or not if not then returm error message. """
        self.ensure_one()
        if self.state not in {'draft', 'sent', 'to_approve'}:
            return _("Some orders are not in a state requiring confirmation.")
        if any(
            not line.display_type
            and not line.is_downpayment
            and not line.product_id
            for line in self.order_line
        ):
            return _("A line on these orders missing a product, you cannot confirm it.")

        return False

    def _is_allowed_to_approve(self, user, department=False):
        if ((department and department.manager_id and self.env.user.id == department.manager_id.sudo().user_id.id) or
                (user.has_group('focus_migration.group_msar_gm') and user.id == self.company_id.gm_user_id.id) or
                (user.has_group('focus_migration.group_msar_ceo') and user.id == self.company_id.ceo_user_id.id)):
            return True
        return False

    def button_confirm(self):
        for sale in self:
            if sale.state in ['draft', 'sent']:
                sale.write({'state': 'to_approve', 'prepare_user_id': self.env.user.id})
            elif sale.state == 'to_approve':
                if not sale._is_allowed_to_approve(self.env.user, sale.department_id):
                    raise UserError("You are not allowed to approve this order.")
                sale.write({'authorise_user_id': self.env.user.id})
                sale.action_confirm()

    def button_send_back(self):
        for sale in self:
            if sale.state == 'to_approve':
                if not sale._is_allowed_to_approve(self.env.user, sale.department_id):
                    raise UserError("You are not allowed to send back this order from this stage.")
                sale.write({'state': 'draft'})

    def action_create_service_delivery(self):
        """Create a delivery picking for service products without affecting stock"""
        StockPicking = self.env['stock.picking']
        StockMove = self.env['stock.move']

        for order in self:
            # Filter service products
            service_lines = order.order_line.filtered(lambda l: l.product_id.type == 'service')
            if not service_lines:
                continue

            # Create picking
            picking_vals = {
                'partner_id': order.partner_id.id,
                'origin': order.name,
                'picking_type_id': order.warehouse_id.out_type_id.id,
                'location_id': order.warehouse_id.lot_stock_id.id,
                'location_dest_id': order.warehouse_id.lot_stock_id.id,  # same location: no stock movement
                'sale_id': order.id,
            }
            picking = StockPicking.create(picking_vals)

            # Create moves for each service line
            for line in service_lines:
                move_vals = {
                    'name': line.name,
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.product_uom_qty,
                    'product_uom': line.product_uom.id,
                    'picking_id': picking.id,
                    'location_id': picking.location_id.id,
                    'location_dest_id': picking.location_dest_id.id,
                }
                StockMove.create(move_vals)

            # Immediately validate the picking (done)
            picking.action_confirm()
            picking.action_assign()
            picking.button_validate()


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    @api.depends('order_id', 'order_id.order_line')
    def get_line_number(self):
        for order in self.mapped('order_id'):
            number = 1
            for line in order.order_line:
                line.line_number = number
                number += 1

    line_number = fields.Integer('Sr.No', compute='get_line_number', store=True)
    customer_lead_date = fields.Date('Lead Time Date', copy=False)

    discount_amount = fields.Monetary(
        string="Discount Amount",
        currency_field='currency_id'
    )

    @api.onchange('discount_amount', 'price_unit', 'product_uom_qty')
    def _onchange_discount_amount(self):
        for line in self:
            total_before_discount = line.price_unit * line.product_uom_qty
            if total_before_discount:
                line.discount = (line.discount_amount / total_before_discount) * 100
            else:
                line.discount = 0.0