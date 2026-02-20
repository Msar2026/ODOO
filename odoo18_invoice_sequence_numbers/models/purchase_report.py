from odoo import models, fields
from odoo.tools.sql import SQL


class PurchaseReport(models.Model):
    _inherit = 'purchase.report'

    # Add new fields safely
    partner_ref = fields.Char('Vendor Reference', readonly=True)
    supplier_order = fields.Char('Supplier Order', readonly=True)
    project_id = fields.Many2one('project.project', 'Project', readonly=True)
    origin = fields.Char('Source Document', readonly=True)
    incoterm_id = fields.Many2one('account.incoterms', 'Incoterm', readonly=True)
    # picking_type_id = fields.Many2one('stock.picking.type', 'Deliver To', readonly=True)
    # effective_date = fields.Date('Effective Date', default=fields.Date.context_today,
    #                              help="This date will be used to compute the Mean Time Between Failure.")

    incoterm_location = fields.Char('Incoterm Location', readonly=True)
    receipt_status = fields.Selection([
        ('none', 'Nothing to Receive'),
        ('partially', 'Partially Received'),
        ('received', 'Received')
    ], 'Receipt Status', readonly=True)
    invoice_status = fields.Selection([
        ('no', 'Nothing to Invoice'),
        ('to invoice', 'To Invoice'),
        ('invoiced', 'Invoiced')
    ], 'Invoice Status', readonly=True)
    payment_term_id = fields.Many2one('account.payment.term', 'Payment Terms', readonly=True)
    prepare_user_id = fields.Many2one('res.users', 'Prepared By', readonly=True)
    authorise_user_id = fields.Many2one('res.users', 'Authorised By', readonly=True)

    def _select(self) -> SQL:
        return SQL(
            """
                %s,
                po.partner_ref as partner_ref,
                po.name as supplier_order,
                po.project_id as project_id,
                po.origin as origin,
                po.incoterm_id as incoterm_id,
                po.incoterm_location as incoterm_location,
                po.receipt_status as receipt_status,
                po.invoice_status as invoice_status,
                po.payment_term_id as payment_term_id,
                po.prepare_user_id as prepare_user_id,
                po.authorise_user_id as authorise_user_id
            """,
            super()._select()
        )
