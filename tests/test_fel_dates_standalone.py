"""Run directly with Python; exercises actual helpers without a database/API."""
import ast
import base64
from datetime import datetime, date, timezone
from pathlib import Path
from types import SimpleNamespace
import unittest
from zoneinfo import ZoneInfo

from lxml import etree


class ValidationError(Exception):
    pass


class DatetimeField:
    current = datetime(2026, 10, 5, 2, 57, 17)

    @classmethod
    def now(cls):
        return cls.current

    @staticmethod
    def to_datetime(value):
        return value or None


source = Path(__file__).resolve().parents[1] / 'models/account.py'
tree = ast.parse(source.read_text(encoding='utf-8-sig'))
model = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'AccountMove')
methods = [n for n in model.body if isinstance(n, ast.FunctionDef)
           and n.name in {'_fel_now_guatemala', '_fel_fecha_hora_emision'}]
fixture = ast.ClassDef(name='Invoice', bases=[], keywords=[], body=methods, decorator_list=[])
namespace = dict(datetime=datetime, timezone=timezone, ZoneInfo=ZoneInfo,
                 fields=SimpleNamespace(Datetime=DatetimeField), base64=base64,
                 etree=etree, ValidationError=ValidationError, _=lambda text: text)
exec(compile(ast.fix_missing_locations(ast.Module(body=[fixture], type_ignores=[])), str(source), 'exec'), namespace)


class DatesTests(unittest.TestCase):
    def setUp(self):
        DatetimeField.current = datetime(2026, 10, 5, 2, 57, 17)
        self.invoice = namespace['Invoice']()
        self.invoice.ensure_one = lambda: None
        self.invoice.invoice_date = False
        self.invoice.fecha_hora_emision_fel = False
        self.invoice.firma_fel = False
        self.invoice.resultado_xml_fel = False
        self.invoice.documento_xml_fel = False

    def test_utc_day_change_uses_guatemala_and_assigns_invoice_date(self):
        self.assertEqual(self.invoice._fel_fecha_hora_emision(), '2026-10-04T20:57:17-06:00')
        self.assertEqual(self.invoice.invoice_date, date(2026, 10, 4))
        self.assertEqual(self.invoice.fecha_hora_emision_fel, DatetimeField.current)

    def test_explicit_date_is_preserved(self):
        self.invoice.invoice_date = date(2026, 10, 3)
        self.assertEqual(self.invoice._fel_fecha_hora_emision(), '2026-10-03T20:57:17-06:00')
        self.assertEqual(self.invoice.invoice_date, date(2026, 10, 3))

    def test_retry_keeps_emission_timestamp(self):
        original = self.invoice._fel_fecha_hora_emision()
        DatetimeField.current = datetime(2026, 10, 6, 8)
        self.assertEqual(self.invoice._fel_fecha_hora_emision(), original)

    def test_date_corrected_before_certification_updates_timestamp(self):
        self.invoice._fel_fecha_hora_emision()
        self.invoice.invoice_date = date(2026, 10, 2)
        self.assertEqual(self.invoice._fel_fecha_hora_emision(), '2026-10-02T20:57:17-06:00')

    def test_local_midnight(self):
        DatetimeField.current = datetime(2026, 10, 5, 6, 0, 0)
        self.assertEqual(self.invoice._fel_fecha_hora_emision(), '2026-10-05T00:00:00-06:00')

    def test_certified_invoice_uses_original_xml_without_mutation(self):
        self.invoice.firma_fel = 'certified'
        xml = b'<GTDocumento><DatosGenerales FechaHoraEmision="2026-10-05T00:00:00-06:00"/></GTDocumento>'
        self.invoice.resultado_xml_fel = base64.b64encode(xml)
        self.assertEqual(self.invoice._fel_fecha_hora_emision(), '2026-10-05T00:00:00-06:00')
        self.assertFalse(self.invoice.invoice_date)
        self.assertFalse(self.invoice.fecha_hora_emision_fel)

    def test_certified_source_xml_fallback(self):
        self.invoice.firma_fel = 'certified'
        self.invoice.resultado_xml_fel = base64.b64encode(b'not XML')
        self.invoice.documento_xml_fel = base64.b64encode(b'<d:GTDocumento xmlns:d="urn:fel"><d:DatosGenerales FechaHoraEmision="2026-10-01T12:30:00-06:00"/></d:GTDocumento>')
        self.assertEqual(self.invoice._fel_fecha_hora_emision(), '2026-10-01T12:30:00-06:00')

    def test_missing_certified_xml_fails_instead_of_inventing_date(self):
        self.invoice.firma_fel = 'certified'
        with self.assertRaisesRegex(ValidationError, 'XML FEL original'):
            self.invoice._fel_fecha_hora_emision()

    def test_annulment_clock_is_local_with_offset(self):
        self.assertEqual(self.invoice._fel_now_guatemala().isoformat(timespec='seconds'), '2026-10-04T20:57:17-06:00')

    def test_xml_builders_use_helpers(self):
        emission = next(n for n in model.body if isinstance(n, ast.FunctionDef) and n.name == 'dte_documento')
        annulment = next(n for n in model.body if isinstance(n, ast.FunctionDef) and n.name == 'dte_anulacion')
        self.assertIn('_fel_fecha_hora_emision', ast.unparse(emission))
        self.assertIn('_fel_fecha_hora_emision', ast.unparse(annulment))
        self.assertIn('_fel_now_guatemala', ast.unparse(annulment))
        self.assertNotIn('datetime.now()', ast.unparse(annulment))


if __name__ == '__main__':
    unittest.main(verbosity=2)
