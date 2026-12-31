"""Small native-rig performance curves. No external runtime dependency.

Damped settle and delayed follow-through adapted from toon.settle / act.late,
claude-2D-animation at b4d3159906b10ee4dbfea7246f244943f136685c.
Copyright (c) 2026 sanskarprajapati — MIT; see ACTING-MIT-LICENSE.txt.
"""
import math

def ease(t,a,b):
    u=max(0.,min(1.,(t-a)/(b-a)))
    return u*u*(3.-2.*u)

def anticipation(t,a,b,c,d):
    return ease(t,a,b)*(1.-ease(t,c,d))

def damped_settle(i,amp=1.,frequency=.42,damping=.72):
    return amp*damping**i*math.cos(i*math.pi*frequency*2.) if 0<=i<9 else 0.

def delayed_followthrough(i,n=8):
    return -.9 if i==0 else damped_settle(i-1) if 0<i<n else 0.
