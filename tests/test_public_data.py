import tempfile
from pathlib import Path
import unittest
from datetime import date, timedelta
from reference.validate_public_data import load_observations, validate


class PublicDataValidationTests(unittest.TestCase):
    def sample(self, folder, dates):
        p = Path(folder) / 'sample.csv'
        p.write_text('observation_date,DTWEXBGS\n'+'\n'.join(f'{day},{value}' for day,value in dates)+'\n')
        return p

    def test_valid_and_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            values = [(date(2024,1,1)+timedelta(days=i), 10+i%7) for i in range(90)]
            values[8] = (values[8][0], '.')
            n, missing, checks = validate(self.sample(temp, values))
            self.assertEqual((n,missing), (len(values)-1,1))
            self.assertGreater(checks, 0)

    def test_duplicate_dates_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            day = date(2024,1,1)
            with self.assertRaises(ValueError):
                load_observations(self.sample(temp, [(day,1), (day,2)]))

    def test_nonfinite_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                load_observations(self.sample(temp, [(date(2024,1,1), 'nan')]))


if __name__ == '__main__':
    unittest.main()
