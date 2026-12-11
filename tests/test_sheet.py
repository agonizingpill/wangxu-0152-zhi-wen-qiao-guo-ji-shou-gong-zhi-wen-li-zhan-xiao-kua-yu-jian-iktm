from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('sheet-record', {'sheet': 'sheet9'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'offer-sheet', {'sheet': None, 'texture': 'ripple', 'maker': 'Lin', 'stock': 8, 'region': 'Asia', 'public_name': 'Reed ripple'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'sheet-record', {'sheet': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'offer-sheet', {'sheet': 'sheet9', 'texture': 'ripple', 'maker': 'Lin', 'stock': 8, 'region': 'Asia', 'public_name': 'Reed ripple'}, role='operator', code='constraint')

    def test_maker_catalog(self):
        response = self.call('maker-catalog', {'maker': 'Lin'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_texture_availability(self):
        response = self.call('texture-availability', {'texture': 'ripple'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_region_offer(self):
        response = self.call('region-offer', {'region': 'Asia'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_paper_supply(self):
        response = self.call('paper-supply', {'minimum': 8}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_withdrawn_sheets(self):
        response = self.call('withdrawn-sheets', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_weight_stock(self):
        response = self.call('weight-stock', {'weight': 140}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_reject_stock_underflow(self):
        self.rejected(409, 'reduce-stock', {'sheet': 'sheet9', 'qty': 9, 'revision': 1}, role='operator', code='stock_conflict')
