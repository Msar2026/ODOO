from odoo import models, api


class AccountMove(models.Model):
    _inherit = 'account.move'

    @api.depends('posted_before', 'state', 'journal_id', 'date', 'move_type', 'origin_payment_id')
    def _compute_name(self):
        # Keep original sorting
        self = self.sorted(lambda m: (m.date, m.ref or '', m._origin.id))

        for move in self:
            if move.state == 'cancel':
                continue

            move_has_name = move.name and move.name != '/'

            # If not posted before and sequence does not match date
            if not move.posted_before and not move._sequence_matches_date():
                move.name = False
                continue

            # Generate sequence if name not set
            if move.date and not move_has_name and move.state != 'draft':
                move._set_next_sequence()

                # --- Remove slashes from the generated name ---
                if move.name:
                    move.name = move.name.replace('/', '')
