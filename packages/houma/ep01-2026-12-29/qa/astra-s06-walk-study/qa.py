"""Offline shot test. Inputs are small rig receipts, NOT a machine verdict on acting."""
import json,glob,math
from pathlib import Path
def report(frames,door=None):
    # door=(left,right,sill_y,shoe_radius) in unzoomed stage space
    contacts=[];violations=[];cross=[];sign=0;last=None;lastfeet={};stationary=[];first=None
    for r in frames:
        f=r['f'];root=r.get('root',r.get('amin_root'))
        gait=next((g for g in r.get('gait',[]) if g['actor']=='amin'),None)
        feet=r.get('ankles') if 'root' in r else gait['actual'] if gait else None
        if not feet:continue
        if gait and gait['active'] and gait['support']!=last:
            last=gait['support'];contacts.append(f)
        if door and root:
            a,b,sill,pad=door
            if root[1]<=sill and first is None:first=(f,round(root[0],2))
            # Count only actually planted ankles near/beyond the sill; check
            # shoe centre + clearance. Do not flag passing/swinging toes in air.
            for side,(x,y) in feet.items():
                if side not in lastfeet or math.dist(lastfeet[side],(x,y))>.25:continue
                if y<=sill and not a+pad<=x<=b-pad:violations.append((f,side,round(x,1),round(y,1)))
        if lastfeet and all(math.dist(feet[k],lastfeet[k])>.5 for k in feet):stationary.append(f)
        dx=feet['right'][0]-feet['left'][0]
        if abs(dx)>2:
            if dx*sign<0:cross.append(f)
            sign=1 if dx>0 else -1
        lastfeet=feet
    return dict(support_changes_including_first=contacts,intervals=[b-a for a,b in zip(contacts,contacts[1:])],first_root_inside=first,planted_outside=violations,lead_exchanges=cross,both_ankles_moving=stationary)
if __name__=='__main__':
    test={};gate=(650,776,415,10)
    for name,d,lo,hi,door in [
       ('V2_bag_retained_from_V1','s06-finish-v1',938,949,None),('V3_bag','s06-finish-v3',964,1000,None),
       ('S02_reference','s02-road-side',2064,2098,None),('V3_door','s06-finish-v3',1028,1116,gate),
       ('V4_door','s06-finish-v4',1028,1116,gate),('V3_out','s06-finish-v3',1336,1410,None),('V4_out','s06-finish-v4',1336,1410,None)]:
        frames=[]
        for path in sorted(glob.glob('../'+d+'/output-render/hd-*.json')):
            frames.extend(r for r in json.load(open(path))['records'] if lo<=r['f']<hi)
        assert len(frames)==hi-lo,(name,len(frames))
        test[name]=report(frames,door)
    study=json.load(open('right1324.json'))
    assert [r['f'] for r in study]==list(range(1325,1410))
    test['study_out']=report(study)
    test['max_ankle_error']=max(r['err'] for r in study)
    test['max_strap_error']=max(r['strap_error'] for r in study)
    by={r['f']:r for r in study};sync=[]
    for event in json.load(open('../s06-finish-v4/V4-CONTACT-EVENTS.json'))['contacts']:
        f=event['frame']
        if f<1336 or event.get('actor')!='amin' or event['kind']!='step':continue
        foot=event['foot'];pt=by[f]['ankles'][foot]
        hold=max(math.dist(pt,by[i]['ankles'][foot]) for i in range(f,min(f+6,1410)))
        sync.append([f,foot,round(hold,3)])
    test['V4_step_cue_6frame_hold_px']=sync
    print(json.dumps(test,indent=1))
    assert len(sync)==4 and max(x[2] for x in sync)<.5
    assert test['V3_door']['planted_outside'] and not test['V4_door']['planted_outside']
    assert len(test['study_out']['lead_exchanges'])==3 and not test['study_out']['both_ankles_moving']
    assert test['max_ankle_error']<.5 and test['max_strap_error']<.5
