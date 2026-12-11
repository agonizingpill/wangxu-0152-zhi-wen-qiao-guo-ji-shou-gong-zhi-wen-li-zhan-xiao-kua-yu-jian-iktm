from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('term-record', {'term': 'term1'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'submit-translation', {'term': None, 'texture': 'ripple', 'language': 'fr', 'phrase': 'papier ondule', 'confidence': 9}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'term-record', {'term': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'submit-translation', {'term': 'term1', 'texture': 'ripple', 'language': 'fr', 'phrase': 'papier ondule', 'confidence': 9}, role='operator', code='constraint')

    def test_sample_vocab(self):
        response = self.call('sample-vocab', {'texture': 'ripple'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_language_variants(self):
        response = self.call('language-variants', {'language': 'fr'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_waiting_terms(self):
        response = self.call('waiting-terms', {'language': 'fr'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_retracted_terms(self):
        response = self.call('retracted-terms', {}, role='admin')
        self.assertEqual(response['count'], 0)

    def test_high_confidence(self):
        response = self.call('high-confidence', {'cutoff': 8}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_surface_names(self):
        response = self.call('surface-names', {'language': 'fr', 'family': 'laid'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_reject_cross_language_code(self):
        self.rejected(400, 'submit-translation', {'term': 'invalid', 'texture': 'ripple', 'language': 'it', 'phrase': 'papier ondule', 'confidence': 9}, role='operator', code='translation_shape')
