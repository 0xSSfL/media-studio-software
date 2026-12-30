"""Opt-in independently authored full-body pose geometry, no renderer dependency."""
from dataclasses import dataclass
import math
from contact_motion import solve_joint

def rot(p,d):
 a=math.radians(d);c=math.cos(a);s=math.sin(a);return p[0]*c-p[1]*s,p[0]*s+p[1]*c
def add(a,b):return a[0]+b[0],a[1]+b[1]
@dataclass(frozen=True)
class BodyPose:
 pelvis:tuple[float,float];feet:tuple[tuple[float,float],tuple[float,float]]
 spine:float;hip_roll:float;shoulder_roll:float
 wrists:tuple[tuple[float,float],tuple[float,float]]
 shoe_angles:tuple[float,float];head_tilt:float;gaze:tuple[float,float];expr:str
 grip_open:tuple[float,float]=(1.,1.);plants:tuple[bool,bool]=(True,True)
 direction:int=1;scale:float=.74;face_controls:dict|None=None;arm_poles:tuple[int,int]=(1,-1);leg_poles:tuple[int,int]=(-1,-1)
 def __post_init__(self):
  if self.direction not in (-1,1) or not math.isfinite(self.scale) or self.scale<=0:raise ValueError("invalid direction or scale")
  if any(len(v)!=2 for v in (self.feet,self.wrists,self.shoe_angles,self.grip_open,self.plants,self.arm_poles,self.leg_poles)):raise ValueError("two limb slots required")
  if any(v not in (-1,1) for v in (*self.arm_poles,*self.leg_poles)):raise ValueError("limb poles must be -1 or +1")

@dataclass(frozen=True)
class BodyDimensions:
    """Measured character-local rig proportions, not global constants."""
    hip_half:float=30
    shoulder_far:float=25
    shoulder_near:float=24
    torso:float=156
    neck_height:float=24
    head_offset:float=102
    leg_upper:float=120
    leg_lower:float=120
    arm_upper:float=103
    arm_lower:float=103
    ankle_height:float=35
    def __post_init__(self):
        if any(not math.isfinite(x) or x<=0 for x in self.__dict__.values()):raise ValueError('positive finite rig dimensions required')

def geometry(p,dims=BodyDimensions()):
 # Art and physical joints share exactly these anchors.
 hip=tuple(rot((x,0),p.hip_roll) for x in (-dims.hip_half,dims.hip_half))
 chest=rot((0,-dims.torso),p.spine);shoulders=tuple(add(chest,rot((x,14),p.shoulder_roll+p.spine)) for x in (-dims.shoulder_far,dims.shoulder_near))
 neck=add(chest,rot((3,-dims.neck_height),p.spine));head=add(neck,rot((5,-dims.head_offset),p.spine*.42))
 legs=[]; arms=[];localfeet=[]
 for i in range(2):
  fx=(p.feet[i][0]-p.pelvis[0])/(p.scale*p.direction);fy=(p.feet[i][1]-p.pelvis[1])/p.scale
  local=(fx,fy);localfeet.append(local);ank=add(local,rot((0,-dims.ankle_height),p.shoe_angles[i]*p.direction))
  knee=solve_joint(hip[i],ank,dims.leg_upper,dims.leg_lower,p.leg_poles[i])
  # wrist key relative to actual shoulder; branch explicit and stable
  wr=add(shoulders[i],p.wrists[i]);el=solve_joint(shoulders[i],wr,dims.arm_upper,dims.arm_lower,p.arm_poles[i])
  legs.append((hip[i],knee,ank));arms.append((shoulders[i],el,wr))
 return hip,chest,shoulders,neck,head,legs,arms,localfeet
