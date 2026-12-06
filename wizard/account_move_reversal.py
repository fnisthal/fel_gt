# -*- encoding: utf-8 -*-

from odoo import models


class AccountMoveReversal(models.TransientModel):
    _inherit = 'account.move.reversal'

    def _prepare_default_reversal(self, move):
        """La nota de crédito hecha con "Revertir" queda referida a su factura (complemento
        ReferenciasNota del NCRE) y usa como motivo FEL el motivo escrito en el asistente."""
        vals = super()._prepare_default_reversal(move)
        if move.move_type in ('out_invoice', 'in_invoice'):
            vals['factura_original_id'] = move.id
            vals['motivo_fel'] = (self.reason or '').strip() or False
        return vals
