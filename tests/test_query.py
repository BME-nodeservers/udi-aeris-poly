import unittest
from unittest.mock import Mock, patch

with patch.dict('sys.modules', {'udi_interface': Mock()}):
    from nodes import query


class Notices(dict):
    def delete(self, key):
        del self[key]


class TestQueryLimit(unittest.TestCase):
    def setUp(self):
        self.weather = query.queries(Mock(), Notices())

    @patch.object(query.requests, 'get')
    def test_api_limit_codes(self, get):
        get.return_value.status_code = 200
        for code in ('maxhits_daily', 'maxhits_min', 'maxhits'):
            with self.subTest(code=code):
                self.weather.notices.clear()
                get.return_value.json.return_value = {
                    'success': False, 'error': {'code': code}
                }
                self.assertIsNone(self.weather._get_weather_data('forecasts'))
                self.assertIn('query_limit', self.weather.notices)

    @patch.object(query.requests, 'get')
    def test_limit_without_json(self, get):
        get.return_value.status_code = 429
        get.return_value.json.side_effect = ValueError()
        self.assertIsNone(self.weather._get_weather_data('observations'))
        self.assertIn('query_limit', self.weather.notices)
        get.return_value.close.assert_called_once()

    @patch.object(query.requests, 'get')
    def test_unrelated_error(self, get):
        data = {'success': False, 'error': {'code': 'invalid_location'}}
        get.return_value.status_code = 200
        get.return_value.json.return_value = data
        self.assertEqual(self.weather._get_weather_data('observations'), data)
        self.assertNotIn('query_limit', self.weather.notices)

    @patch.object(query.requests, 'get')
    def test_success_clears_only_limit_notice(self, get):
        self.weather.notices.update(query_limit='Limit', loc='Missing location')
        get.return_value.status_code = 200
        data = {'success': True, 'error': None, 'response': []}
        get.return_value.json.return_value = data
        self.assertEqual(self.weather._get_weather_data('observations/summary'), data)
        self.assertEqual(self.weather.notices, {'loc': 'Missing location'})
