import base64

from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestNotaCreditoDesdeFactura(TransactionCase):

    def test_revertir_llena_factura_original_y_motivo(self):
        company = self.env.company
        journal = self.env['account.journal'].create({
            'name': 'Ventas prueba NC', 'code': 'TNCF', 'type': 'sale', 'company_id': company.id,
        })
        account = self.env['account.account'].search([
            ('account_type', '=', 'income'), ('company_ids', 'in', company.id)], limit=1)
        partner = self.env['res.partner'].create({'name': 'Cliente NC'})
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice', 'journal_id': journal.id, 'partner_id': partner.id,
            'invoice_date': fields.Date.context_today(self.env.user),
            'invoice_line_ids': [(0, 0, {'name': 'Servicio', 'price_unit': 100, 'quantity': 1,
                                         'account_id': account.id, 'tax_ids': [(6, 0, [])]})],
        })
        invoice.action_post()

        wizard = self.env['account.move.reversal'].with_context(
            active_model='account.move', active_ids=invoice.ids).create({
                'reason': ' Producto dañado ', 'journal_id': journal.id,
                'date': invoice.invoice_date,
            })
        action = wizard.refund_moves()
        credit_note = self.env['account.move'].browse(action['res_id'])

        self.assertEqual(credit_note.move_type, 'out_refund')
        self.assertEqual(credit_note.factura_original_id, invoice)
        self.assertEqual(credit_note.motivo_fel, 'Producto dañado')

        wizard_sin_motivo = self.env['account.move.reversal'].with_context(
            active_model='account.move', active_ids=invoice.ids).create({
                'journal_id': journal.id, 'date': invoice.invoice_date,
            })
        otra = self.env['account.move'].browse(wizard_sin_motivo.refund_moves()['res_id'])
        self.assertEqual(otra.factura_original_id, invoice)
        self.assertFalse(otra.motivo_fel)


@tagged('post_install', '-at_install')
class TestNitReceptorAnulacion(TransactionCase):

    def test_anulacion_usa_el_nit_de_la_certificacion(self):
        if not self.env.company.vat:
            self.env.company.vat = 'CF'
        journal = self.env['account.journal'].create({
            'name': 'Ventas prueba anulación', 'code': 'TANF', 'type': 'sale',
            'company_id': self.env.company.id, 'tipo_documento_fel': 'FACT',
        })
        partner = self.env['res.partner'].create({
            'name': 'Cliente NIT FEL', 'vat': '111-1', 'nit_facturacion_fel': '222-2'})
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice', 'journal_id': journal.id, 'partner_id': partner.id,
            'invoice_date': fields.Date.context_today(self.env.user),
            'firma_fel': 'ABCDEF01-2345-6789-ABCD-EF0123456789',
            'documento_xml_fel': base64.b64encode(
                b'<GTDocumento><DatosGenerales FechaHoraEmision="2026-12-01T10:00:00-06:00"/></GTDocumento>'),
            'invoice_line_ids': [(0, 0, {'name': 'Servicio', 'price_unit': 10})],
        })
        self.assertEqual(invoice._fel_nit_receptor('FACT'), '2222')
        datos = invoice.dte_anulacion().xpath("//*[local-name()='DatosGenerales']")[0]
        self.assertEqual(datos.get('IDReceptor'), '2222')
        self.assertEqual(datos.get('NumeroDocumentoAAnular'), invoice.firma_fel)
        self.assertEqual(datos.get('FechaEmisionDocumentoAnular'), '2026-12-01T10:00:00-06:00')

        partner.nit_facturacion_fel = False
        self.assertEqual(invoice._fel_nit_receptor('FACT'), '1111')
