from odoo import models, fields
from odoo.tools.sql import SQL


class SaleReport(models.Model):
    _inherit = 'sale.report'

    order_line_id = fields.Many2one(
        'sale.order.line',
        string='Order Line',
        readonly=True
    )
    # Relations
    partner_invoice_id = fields.Many2one('res.partner', readonly=True)
    partner_shipping_id = fields.Many2one('res.partner', readonly=True)
    payment_term_id = fields.Many2one('account.payment.term', readonly=True)
    # project_id = fields.Many2one('project.project', readonly=True)
    journal_id = fields.Many2one('account.journal', readonly=True)
    opportunity_id = fields.Many2one('crm.lead', readonly=True)
    incoterm = fields.Many2one('account.incoterms', readonly=True)
    # warehouse_id = fields.Many2one('stock.warehouse', readonly=True)

    prepare_user_id = fields.Many2one('res.users', readonly=True)
    authorise_user_id = fields.Many2one('res.users', readonly=True)
    purchasing_manager_id = fields.Many2one('res.users', readonly=True)

    # Simple fields
    customer_email = fields.Char(readonly=True)
    customer_phone = fields.Char(readonly=True)
    customer_po_number = fields.Char(readonly=True)
    final_recipient = fields.Char(readonly=True)
    origin = fields.Char(readonly=True)
    incoterm_location = fields.Char(readonly=True)
    picking_policy = fields.Selection([
        ('direct', 'As soon as possible'),
        ('one', 'When all products are ready')],
        string='Shipping Policy', required=True, default='direct',
        help="If you deliver all products at once, the delivery order will be scheduled based on the greatest "
             "product lead time. Otherwise, it will be based on the shortest.")

    delivery_status = fields.Selection([
        ('pending', 'Not Delivered'),
        ('started', 'Started'),
        ('partial', 'Partially Delivered'),
        ('full', 'Fully Delivered'),
    ], string='Delivery Status', compute='_compute_delivery_status', store=True,
        help="Blue: Not Delivered/Started\n\
                Orange: Partially Delivered\n\
                Green: Fully Delivered")

    effective_date = fields.Datetime(readonly=True)
    commitment_date = fields.Datetime(readonly=True)
    date_order = fields.Datetime(readonly=True)


    def _select_sale(self):
        return super()._select_sale() + """
            , s.partner_invoice_id
            , s.partner_shipping_id
            , s.payment_term_id
       
            , s.journal_id
            , s.opportunity_id
            , s.incoterm
            , s.incoterm_location
            , s.picking_policy
            , s.commitment_date
            , s.effective_date
            , s.date_order
          
            

            , s.prepare_user_id
            , s.authorise_user_id
            , s.purchasing_manager_id

            , s.client_order_ref AS customer_po_number
            , s.origin
            , s.final_recipient
            , s.delivery_status

            , partner.email AS customer_email
            , partner.phone AS customer_phone

            , l.id AS order_line_id
        """

    def _group_by_sale(self):
        return super()._group_by_sale() + """
            , s.partner_invoice_id
            , s.partner_shipping_id
            , s.payment_term_id
            , s.project_id
            , s.journal_id
            , s.opportunity_id
            , s.incoterm
            , s.incoterm_location
            , s.picking_policy
            , s.commitment_date
            , s.effective_date
            , s.date_order
          
          

            , s.prepare_user_id
            , s.authorise_user_id
            , s.purchasing_manager_id

            , s.client_order_ref
            , s.origin
            , s.final_recipient
            , s.delivery_status

            , partner.email
            , partner.phone

            , l.id
        """
