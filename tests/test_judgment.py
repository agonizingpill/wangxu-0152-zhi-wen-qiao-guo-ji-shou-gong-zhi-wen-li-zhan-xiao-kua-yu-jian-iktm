from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('judgment-record', {'judgment': 'probe-fr'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'label-query', {'judgment': None, 'language': 'fr', 'query_phrase': 'papier ondule', 'texture': 'ripple', 'grade': 3}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'judgment-record', {'judgment': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'label-query', {'judgment': 'probe-fr', 'language': 'fr', 'query_phrase': 'papier ondule', 'texture': 'ripple', 'grade': 3}, role='operator', code='constraint')

    def test_locale_probes(self):
        response = self.call('locale-probes', {'language': 'fr'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_exact_label(self):
        response = self.call('exact-label', {'query_phrase': 'papier ondule', 'language': 'fr'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_graded_levels(self):
        response = self.call('graded-levels', {'language': 'fr'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_wrong_texture_labels(self):
        response = self.call('wrong-texture-labels', {'texture': 'ripple'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_void_labels(self):
        response = self.call('void-labels', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_query_coverage(self):
        response = self.call('query-coverage', {'floor': 1}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_per_language_exact_query(self):
        response = self.call('score-locale', {'language': 'fr'}, role='operator')
        self.assertEqual(response['queries'], 1)
        self.assertEqual(response['minimum_score'], 1.0)
