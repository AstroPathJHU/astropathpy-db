"""
create annotations
"""
import SciServer.CasJobs as cj
from ..img import imgtools as img
import cv2
import numpy as np


def getTopn(img, sd=15, n=5):
    #
    gauss = cv2.GaussianBlur(img, (7, 7), sd)
    #
    g2 = gauss.reshape(-1)
    value = int(np.floor(-0.2 * len(g2)))
    inds = np.argpartition(g2, value)[value:]
    ind = np.random.choice(inds, 5)
    rows, columns = np.unravel_index(ind, (949, 1068))
