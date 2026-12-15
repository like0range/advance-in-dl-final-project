import cv2
import numpy as np
from auto_direction import arrow_maps, arrow_evidence, triangle, label_roles

def test_visual_evidence():
    ink=np.zeros((80,100),np.uint8)
    cv2.line(ink,(20,40),(54,40),1,1)
    cv2.fillPoly(ink,[np.int32([[50,36],[59,40],[50,44]])],1)
    assert {e['role'] for e in arrow_evidence(arrow_maps(ink),[59,40],np.array([1,0]))}=={'input'}
    assert not arrow_evidence(arrow_maps(ink*0),[59,40],np.array([1,0]))
    gray=np.full((100,120),255,np.uint8)
    cv2.polylines(gray,[np.int32([[21,20],[21,80],[90,50]])],True,0,2)
    assert tuple(triangle(gray,[18,17,94,84])[2])==(1,0)
    ps=[dict(id='ext',owner='ext',xy=[10,10])]
    items=[([[4,3],[18,3],[18,14],[4,14]],'VIN',.95)]
    assert label_roles(items,ps,{})['ext'][0]['role']=='output'
    assert not label_roles(items,ps+[dict(id='p',owner='b',xy=[11,10])],{})['ext']

if __name__=='__main__':
    test_visual_evidence()
