"""Infer block-level signal direction from raster evidence and recovered topology."""
from pathlib import Path
import re
import cv2
import numpy as np

AXES=np.array([(1,0),(-1,0),(0,1),(0,-1)])
def inward(port,block,net):
    xy=np.array(port['xy'])
    if block is not None:
        x,y,r,b=block['bbox_xyxy']
        distances=np.abs([xy[0]-x,xy[0]-r,xy[1]-y,xy[1]-b])
        idx=np.argsort(distances)
        if distances[idx[0]]<=16 and distances[idx[1]]-distances[idx[0]]>=2:
            return AXES[idx[0]]
    elif net:
        # External boundary: a vector pointing away from the interior wire.
        dirs=[]
        for seg in net['segments']:
            a,b=np.array(seg['endpoints'])
            if np.linalg.norm(a-xy)>np.linalg.norm(b-xy):a,b=b,a
            length=np.linalg.norm(a-b)
            if length>=8 and np.linalg.norm(a-xy)<=10:
                dirs.append((a-b)/length)
        if dirs and np.linalg.norm(np.mean(dirs,axis=0))>.8:
            return np.mean(dirs,axis=0)
    return None

def arrow_templates():
    """Signed ink/white templates. The shaft and taper distinguish a dot or corner."""
    templates=[]
    for length in (6,9,13,17):
        half=max(3,round(length*.45))
        template=np.zeros((2*half+7,length+11),np.uint8)
        y=half+3; tip=length+6
        cv2.fillPoly(template,[np.int32([[6,y-half],[tip,y],[6,y+half]])],1)
        cv2.line(template,(0,y),(6,y),1,1 if length<10 else 2)
        for turn,d in enumerate([(1,0),(0,-1),(-1,0),(0,1)]):
            t=np.ascontiguousarray(np.rot90(template,turn))
            mark=np.zeros_like(template);mark[y,tip]=1
            ty,tx=np.argwhere(np.rot90(mark,turn))[0]
            templates.append((t,int(tx),int(ty),d))
    return templates

def arrow_maps(ink):
    maps=[]
    for tpl,tx,ty,d in arrow_templates():
        score=cv2.matchTemplate(ink,tpl,cv2.TM_CCOEFF_NORMED)
        maps.append((score,tx,ty,np.asarray(d)))
    return maps

def arrow_evidence(maps,xy,normal):
    if normal is None:return []
    x,y=np.rint(xy).astype(int);best={}
    for scores,tx,ty,d in maps:
        alignment=float(d@normal)
        if abs(alignment)<.8:continue
        h,w=scores.shape
        l,r=max(0,x-tx-10),min(w,x-tx+11)
        t,b=max(0,y-ty-10),min(h,y-ty+11)
        if r<=l or b<=t:continue
        patch=scores[t:b,l:r]
        yy,xx=np.indices(patch.shape)
        dx=xx+l+tx-x;dy=yy+t+ty-y
        valid=(dx*dx+dy*dy<=100)&(abs(dx*d[1]-dy*d[0])<=4)
        ranked=np.where(valid,patch-.009*np.hypot(dx,dy),-1)
        a,c=np.unravel_index(ranked.argmax(),ranked.shape)
        role='input' if alignment>0 else 'output'
        score=float(ranked[a,c])
        if score>=.65 and (role not in best or score>best[role]['score']):
            best[role]=dict(source='arrow',role=role,xy=[int(c+l+tx),int(a+t+ty)],score=score,axis=d.tolist())
    return list(best.values())

def triangle(gray,box):
    x,y,r,b=map(int,box)
    h,w=gray.shape
    x,y=max(0,x),max(0,y)
    patch=gray[y:min(h,b+1),x:min(w,r+1)]
    if min(patch.shape,default=0)<12:return None
    contours=cv2.findContours(np.uint8(patch<160),cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)[0]
    for contour in sorted(contours,key=cv2.contourArea,reverse=True):
        pts=cv2.approxPolyDP(contour,.035*cv2.arcLength(contour,True),True).reshape(-1,2)
        if len(pts)!=3:continue
        span=np.ptp(pts,axis=0)
        if span[0]<.55*patch.shape[1] or span[1]<.55*patch.shape[0]:continue
        for i,tip in enumerate(pts):
            a,b=pts[(i+1)%3],pts[(i+2)%3]
            mid=(a+b)/2; v=tip-mid
            axis=AXES[np.argmax(AXES@v)]
            side=np.array([-axis[1],axis[0]])
            if abs((a-b)@axis)>.12*np.linalg.norm(a-b) or abs(v@side)>.15*np.linalg.norm(a-b):continue
            return tip+[x,y],mid+[x,y],axis
    return None

def label_roles(words,ports,blocks):
    results={p['id']:[] for p in ports}
    for polygon,word,conf in words:
        if conf<.55:continue
        token=re.sub(r'[\s_<>:\[\]0-9]','',word.upper())
        if token in {'IN','INPUT','VIN','DIN','DATAIN','CLKIN','RESET','START'}:role='input'
        elif token in {'OUT','OUTPUT','VOUT','DOUT','DATAOUT','CLKOUT','ADCOUT','EOC'}:role='output'
        else:continue
        pts=np.array(polygon);lo=pts.min(0);hi=pts.max(0)
        ranked=sorted((float(np.linalg.norm(np.maximum(np.maximum(lo-p['xy'],p['xy']-hi),0))),p['id'],p['owner']) for p in ports)
        if not ranked or ranked[0][0]>22 or len(ranked)>1 and ranked[1][0]-ranked[0][0]<4:continue
        _,pid,owner=ranked[0]
        # The external source drives VIN; an external output receives the diagram signal.
        local=role if owner in blocks else {'input':'output','output':'input'}[role]
        results[pid].append(dict(source='port_label',role=local,text=word,score=float(conf),bbox=[*lo.astype(int).tolist(),*hi.astype(int).tolist()]))
    return results

def infer(image_path,topology,cache,reader):
    key=str(image_path)
    if key not in cache:
        gray=cv2.imread(key,cv2.IMREAD_GRAYSCALE)
        if gray is None:raise ValueError(key)
        cache.clear()
        cache[key]=(gray,arrow_maps(np.uint8(gray<160)),reader.readtext(gray))
    gray,maps,words=cache[key]
    blocks={b['id']:b for b in topology['blocks']}
    nets={p['id']:n for n in topology['nets'] for p in n['ports']}
    ports=[p for n in topology['nets'] for p in n['ports']]+topology['unmatched_ports']
    cues=label_roles(words,ports,blocks)
    triangles={bid:triangle(gray,b['bbox_xyxy']) for bid,b in blocks.items()}
    roles={}
    for p in ports:
        pid=p['id']; normal=inward(p,blocks.get(p['owner']),nets.get(pid))
        for cue in arrow_evidence(maps,p['xy'],normal):
            tip=np.asarray(cue['xy'])
            distance=np.linalg.norm(tip-p['xy'])
            if any(q['id']!=pid and np.linalg.norm(tip-q['xy'])<distance+2 for q in ports):
                continue
            cues[pid].append(cue)
        tri=triangles.get(p['owner'])
        if tri is not None:
            tip,mid,axis=tri; xy=np.array(p['xy'])
            # A pin near the apex is output. Pins beside the base face are inputs.
            if np.linalg.norm(xy-tip)<=12:role='output'
            elif normal is not None and normal@axis>.85 and abs((xy-mid)@axis)<=12:role='input'
            else:role=None
            if role:cues[pid].append(dict(source='triangle_orientation',role=role,tip=tip.astype(int).tolist(),base_midpoint=mid.tolist(),axis=axis.tolist()))
        options={e['role'] for e in cues[pid]}
        roles[pid]=dict(role=next(iter(options)) if len(options)==1 else 'unknown',evidence=cues[pid],xy=p['xy'],reason='agreement' if len(options)==1 else 'conflict' if options else 'no_evidence')
    edges=[];unknown=[]
    for n in topology['nets']:
        ps=n['ports']
        if not ps:continue
        sources=[p for p in ps if roles[p['id']]['role']=='output']
        sinks=[p for p in ps if roles[p['id']]['role']=='input']
        inferred=False
        if not sources and len(ps)==2 and len(sinks)==1 and any(e['source']=='arrow' for e in cues[sinks[0]['id']]):
            other=next(p for p in ps if p!=sinks[0])
            if not cues[other['id']] and other['owner']!=sinks[0]['owner']:
                sources=[other];inferred=True
        linked=set()
        if len(sources)==1:
            src=sources[0]
            for dst in sinks:
                if src['owner']==dst['owner']:continue
                edges.append(dict(net_id=n['id'],src_port=src['id'],dst_port=dst['id'],**{'from':src['owner'],'to':dst['owner']},inference='unique_other_endpoint_of_receiving_arrow' if inferred else 'port_roles'))
                linked.update([src['id'],dst['id']])
        unresolved=[p['id'] for p in ps if p['id'] not in linked]
        if unresolved:unknown.append(dict(net_id=n['id'],status='unknown',ports=unresolved,reason='multiple_sources' if len(sources)>1 else 'no_source' if not sources else 'no_sink' if not sinks else 'same_owner_or_unresolved_port'))
    return dict(method='automatic_raster_evidence',port_roles=roles,port_edges=edges,unknown=unknown,unmatched_ports=topology['unmatched_ports'],signal_edges=[{'from':a,'to':b} for a,b in sorted({(e['from'],e['to']) for e in edges})])

def predict_cases(project,results,variants):
    """Run inference without loading references, manual evidence files, or scoring code."""
    import easyocr
    import json
    import torch
    torch.set_num_threads(4)
    reader=easyocr.Reader(['en'],gpu=False,verbose=False)
    image_dir=project/'graph_handoff_1945861 2/images'
    images=json.loads((project/'test_scope.json').read_text())['included_image_ids']
    cache={}
    for name in images:
        for variant in variants:
            dest=results/variant/name
            topology=json.loads((dest/'08_connectivity.json').read_text())
            graph=infer(image_dir/(name+'.png'),topology,cache,reader)
            (dest/'09_directed_graph.json').write_text(json.dumps(graph,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':
    import argparse
    root=Path(__file__).resolve().parent
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,default=root.parent)
    parser.add_argument('--results',type=Path,default=root/'results')
    args=parser.parse_args()
    predict_cases(args.project,args.results,['predictions_filtered/yolov6'])
