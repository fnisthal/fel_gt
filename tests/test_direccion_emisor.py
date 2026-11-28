from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestDireccionEmisor(TransactionCase):

    def _texto(self, street, street2):
        partner = self.env['res.partner'].new({'name': 'Emisor', 'street': street, 'street2': street2})
        return self.env['account.move']._fel_texto_direccion(partner)

    def test_calle_y_complemento(self):
        self.assertEqual(
            self._texto('14 AVENIDA, 16-71 BODEGA A14 DB6 NIVEL 1 FASE I,',
                        'COMPLEJO INDUSTRIAL NUEVO NARANJO, CONDADO EL NARANJO, ZONA 4'),
            '14 AVENIDA, 16-71 BODEGA A14 DB6 NIVEL 1 FASE I, COMPLEJO INDUSTRIAL NUEVO NARANJO, CONDADO EL NARANJO, ZONA 4',
        )

    def test_solo_calle_sin_coma_final(self):
        self.assertEqual(self._texto('5a. avenida 1-23 zona 1, ', False), '5a. avenida 1-23 zona 1')

    def test_sin_direccion(self):
        self.assertEqual(self._texto(False, '  '), 'Ciudad')


@tagged('post_install', '-at_install')
class TestDescripcionItem(TransactionCase):

    def test_solo_descripcion_adicional_vacia_usa_nombre(self):
        journal = self.env['account.journal'].search([('type', '=', 'sale')], limit=1)
        journal.write({
            'incluir_referencia_producto_fel': False,
            'incluir_nombre_producto_fel': False,
            'incluir_descripcion_adicional_fel': True,
        })
        product = self.env['product.product'].create({'name': 'Acetaminofén 500mg', 'default_code': '16'})
        partner = self.env['res.partner'].create({'name': 'Cliente'})
        move = self.env['account.move'].create({
            'move_type': 'out_invoice', 'journal_id': journal.id, 'partner_id': partner.id,
            'invoice_line_ids': [
                (0, 0, {'product_id': product.id, 'name': '[16] Acetaminofén 500mg', 'price_unit': 1}),
                (0, 0, {'product_id': product.id, 'name': '[16] Acetaminofén 500mg\nTableta, vía oral', 'price_unit': 1}),
            ],
        })
        sin_adicional, con_adicional = move.invoice_line_ids
        self.assertEqual(move.construir_descripcion_fel(sin_adicional), 'Acetaminofén 500mg')
        self.assertEqual(move.construir_descripcion_fel(con_adicional), 'Tableta, vía oral')
