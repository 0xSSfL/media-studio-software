import json,math
r=[]
for a,b in [(632,1120),(1120,1610),(1610,2098)]:
 j=json.load(open(f'output-render/hd-{a:04}-{b:04}.json'));r+=j['records']
assert len(r)==1466 and all(q['f']==632+i for i,q in enumerate(r))
bike=[q for q in r if q.get('bike')]
assert len(bike)==1466
actual_base=[(873.,503.),(1008.5,462.5)]
clear=[]
for q in bike:
 d=420-q['bike']['travel'];dy=-.30*d
 for x,y in actual_base:
  xx=x+d;yy=y+dy;clear.append(yy-(480-.30*(xx-900)))
assert min(clear)>14.8 and max(clear)<15.1
assert all(q['bike']['travel']==420 for q in bike if q['f']>=696)
g=[(q['f'],a) for q in r for a in q.get('gait',[]) if a['active']]
m=max(q['bike_grip_error'] for q in bike)
print(json.dumps({'bike_first_frame':632,'bike_stop_frame':696,'bike_hold_frames':len(bike),'max_real_handle_grip_error_px':m,'max_active_gait_error_px':max(a['target_error'] for _,a in g),'crossed_gait_flags':[(f,a['actor']) for f,a in g if a['screen_crossed']],'front_tire_contact_at_stop':actual_base[0],'rear_tire_contact_at_stop':actual_base[1],'road_clearance_min_px':min(clear),'road_clearance_max_px':max(clear),'curb_parallel_travel_px':420,'wheel_angle_at_stop_rad':bike[-1]['bike']['wheel_angle_rad'],'render_worker_seconds':[json.load(open(f'output-render/hd-{a:04}-{b:04}.json'))['elapsed'] for a,b in [(632,1120),(1120,1610),(1610,2098)]]},indent=2))
