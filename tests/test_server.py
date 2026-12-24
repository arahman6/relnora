import tempfile
import unittest
from pathlib import Path
import server

class StudioTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.old=server.DB
        server.DB=Path(self.temp.name)/'test.sqlite'
        server.initialize()
    def tearDown(self):
        server.DB=self.old
        self.temp.cleanup()
    def test_seed_and_relationships(self):
        server.initialize()
        self.assertEqual(len(server.schema()),4)
        self.assertEqual(server.query('SELECT COUNT(*) FROM orders')['rows'],[[5]])
        self.assertEqual(len(next(t for t in server.schema() if t['name']=='order_items')['foreignKeys']),2)
    def test_query_and_write(self):
        self.assertEqual(len(server.query('SELECT * FROM customers')['rows']),4)
        self.assertEqual(server.query("UPDATE orders SET status='completed' WHERE id=1005")['affected'],1)
        with self.assertRaises(Exception): server.query('DELETE FROM customers WHERE id=1')
        self.assertEqual(server.query('SELECT COUNT(*) FROM customers')['rows'],[[4]])
    def test_model_creation(self):
        server.create_table({'name':'reviews','columns':[{'name':'id','type':'INTEGER','primary':True},{'name':'customer_id','type':'INTEGER','reference':{'table':'customers','column':'id'}}]})
        self.assertEqual(next(t for t in server.schema() if t['name']=='reviews')['foreignKeys'][0]['table'],'customers')
        with self.assertRaises(Exception):server.query('INSERT INTO reviews VALUES (1,999)')
    def test_limits_and_quoting(self):
        r=server.query('WITH RECURSIVE n(x) AS (VALUES(1) UNION ALL SELECT x+1 FROM n WHERE x<1100) SELECT * FROM n')
        self.assertTrue(r['truncated']);self.assertEqual(len(r['rows']),1000)
        server.create_table({'name':'odd"table','columns':[{'name':'a','type':'TEXT'}]})
        self.assertIn('odd"table',[t['name'] for t in server.schema()])
        with self.assertRaises(Exception):server.query('SELECT 1; SELECT 2')
        with self.assertRaises(ValueError):server.create_table({'name':'bad','columns':[]})

if __name__=='__main__': unittest.main()
