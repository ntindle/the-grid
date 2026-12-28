from decimal import Decimal
import unittest
import numpy as np

from grid.replay import utc_ns,format_utc
from grid.tonga_coincidence import MINUTE, offsets, scan, standardize, summarize_block


class TestCoincidence(unittest.TestCase):
    def test_injection_shifts_and_masks(self):
        z=np.zeros((3,12))
        # A common origin at index 2 with delays 1,3,5.
        z[0,3]=5;z[1,5]=6;z[2,7]=7
        z[2,0]=np.nan
        shifts=np.array([[1,3,5],[1,2,4]])
        v,p,n=scan(z,shifts)
        self.assertEqual((v[0,2],p[0,2],n[0,2]),(7,7,0))
        self.assertNotEqual(p[1,2],7)
        self.assertEqual(v[0,-1],0)
        self.assertEqual(p[0,-1],0)
        z[2,7]=np.nan
        v,p,n=scan(z,shifts)
        self.assertEqual((v[0,2],p[0,2]),(3,3))

    def test_both_signs_and_full_search_summary(self):
        z=np.array([[5,-5,0,0],[6,6,-5,np.nan],[np.nan,-6,-5,np.nan]])
        v,p,n=scan(z,np.array([[0,0,0],[0,0,0]]))
        r=summarize_block(v,p,n)
        self.assertEqual(r["trials"],8)
        self.assertEqual(r["maximum"],2)
        self.assertEqual(r["ties"],6)
        self.assertEqual(r["by_exact_site_mask"]["3"],{"trials":2,"maximum":2,"ties":2})
        self.assertEqual(r["by_exact_site_mask"]["1"]["maximum"],0)
        r=summarize_block(np.zeros((1,2),dtype=np.uint8),np.zeros((1,2),dtype=np.uint8),np.zeros((1,2),dtype=np.uint8))
        self.assertIsNone(r["maximum"])
        self.assertEqual(r["scoreable"],0)

    def test_training_bounds_and_zero_mad(self):
        t0=utc_ns("2022-01-01T00:00:00Z")
        values=[0,1,-1,0]*30+[100]*20
        trace=[(t0+i*MINUTE,{},Decimal(x)) for i,x in enumerate(values)]
        z,b=standardize(trace,format_utc(t0),format_utc(t0+120*MINUTE))
        self.assertEqual(b["training_labels"],111)
        self.assertLess(b["mad_hpa"],2)
        self.assertGreater(z[-1],4)
        trace=[(t,{},Decimal(0)) for t,_,_ in trace]
        z,b=standardize(trace,format_utc(t0),format_utc(t0+120*MINUTE))
        self.assertTrue(np.isnan(z).all())

    def test_rounding_and_validation(self):
        np.testing.assert_array_equal(offsets([0,9000,27000],[300]),[[0,1,2]])
        with self.assertRaises(ValueError): offsets([1],[0])
        with self.assertRaises(ValueError): scan(np.zeros((2,2)),np.array([[1,-1]]))
        with self.assertRaises(ValueError): summarize_block(np.array([[0]],dtype=np.uint8),np.array([[1]],dtype=np.uint8),np.array([[0]],dtype=np.uint8))
