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
