import unittest
import numpy as np
from grid.fusion import score, fit_background, empirical_p

class FusionTests(unittest.TestCase):
    def test_independent(self):
        self.assertAlmostEqual(score(np.full((1,100),.5),(np.zeros(100),np.ones(100),np.eye(100)))[0],5)
    def test_correlated(self):
        cov=.9*np.eye(100)+.1*np.ones((100,100))
        self.assertAlmostEqual(score(np.full((1,100),.5),(np.zeros(100),np.ones(100),cov))[0],5/np.sqrt(10.9))
    def test_fit(self):
        model=fit_background(np.random.default_rng(1).normal(size=(1000,3)))
        self.assertEqual(score(np.zeros((2,3)),model).shape,(2,))
    def test_p(self):
        self.assertEqual(empirical_p(3,[1,2,3,4]),.6)
