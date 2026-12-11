from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('texture-record', {'texture': 'ripple'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'register-texture', {'texture': None, 'workshop': 'Harum', 'family': 'laid', 'roughness': 3, 'weight': 140}, role='admin', code='invalid_input')

    def test_reject_writer_with_insufficient_role(self):
        self.rejected(403, 'register-texture', {'texture': 'ripple', 'workshop': 'Harum', 'family': 'laid', 'roughness': 3, 'weight': 140}, role='viewer', code='forbidden')

    def test_reject_missing_reference(self):
        self.rejected(404, 'texture-record', {'texture': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'register-texture', {'texture': 'ripple', 'workshop': 'Harum', 'family': 'laid', 'roughness': 3, 'weight': 140}, role='admin', code='constraint')

    def test_workshop_swatches(self):
        response = self.call('workshop-swatches', {'workshop': 'Harum'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_grammage_range(self):
        response = self.call('grammage-range', {'low': 100, 'high': 160}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_surface_families(self):
        response = self.call('surface-families', {'workshop': 'Harum'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_touch_grade(self):
        response = self.call('touch-grade', {'min': 3}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_withdrawn_textures(self):
        response = self.call('withdrawn-textures', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_lightweight_sample(self):
        response = self.call('lightweight-sample', {'family': 'laid', 'max': 150}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_reject_unknown_screen(self):
        self.rejected(400, 'register-texture', {'texture': 'ripple', 'workshop': 'Harum', 'family': 'plastic', 'roughness': 3, 'weight': 140}, role='admin', code='paper_family')
