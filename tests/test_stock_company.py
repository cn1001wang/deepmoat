import unittest

import pandas as pd
from sqlalchemy import Text, create_engine
from sqlalchemy.orm import Session

from app.crud.crud_company import save_stock_company
from app.models.models import StockCompany


class StockCompanyTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        StockCompany.__table__.create(self.engine)
        self.session = Session(self.engine)

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_long_company_text_is_not_limited_to_2000_characters(self):
        long_text = "公司介绍" * 1000
        save_stock_company(
            self.session,
            pd.DataFrame(
                [
                    {
                        "ts_code": "000983.SZ",
                        "introduction": long_text,
                        "main_business": long_text,
                        "business_scope": long_text,
                    }
                ]
            ),
        )

        company = self.session.get(StockCompany, "000983.SZ")
        self.assertEqual(company.introduction, long_text)
        self.assertEqual(company.main_business, long_text)
        self.assertEqual(company.business_scope, long_text)

    def test_unbounded_company_fields_use_text_columns(self):
        for field in ("introduction", "main_business", "business_scope"):
            self.assertIsInstance(StockCompany.__table__.c[field].type, Text)


if __name__ == "__main__":
    unittest.main()
