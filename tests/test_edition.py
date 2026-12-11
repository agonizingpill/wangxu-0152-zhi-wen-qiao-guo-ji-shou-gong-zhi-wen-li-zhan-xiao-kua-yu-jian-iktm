from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_reject_nonconforming_field(self):
        self.rejected(400, 'publish-locale', {'edition': None, 'language': 'fr', 'minimum': 1, 'threshold': 0.8}, role='admin', code='invalid_input')

    def test_reject_writer_with_insufficient_role(self):
        self.rejected(403, 'publish-locale', {'edition': 'edition7', 'language': 'fr', 'minimum': 1, 'threshold': 0.8}, role='viewer', code='forbidden')

    def test_reject_missing_reference(self):
        self.rejected(404, 'edition-record', {'edition': 'not-registered'}, role='viewer', code='missing_record')

    def test_release_book(self):
        response = self.call('release-book', {'language': 'fr'}, role='viewer')
        self.assertEqual(response['count'], 0)

    def test_language_status(self):
        response = self.call('language-status', {}, role='viewer')
        self.assertEqual(response['count'], 0)

    def test_stale_release_book(self):
        response = self.call('stale-release-book', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_high_quality_release(self):
        response = self.call('high-quality-release', {'cutoff': 0.8}, role='viewer')
        self.assertEqual(response['count'], 0)

    def test_releases_sample_floor(self):
        response = self.call('releases-sample-floor', {'minimum': 1}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_reject_incomplete_locale_samples(self):
        self.rejected(409, 'publish-locale', {'edition': 'edition7', 'language': 'fr', 'minimum': 2, 'threshold': 0.8}, role='admin', code='relevance_gate')
