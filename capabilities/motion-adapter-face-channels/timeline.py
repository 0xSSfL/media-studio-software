"""Delivered edit, one-based output at 12 fps. Actor and screen actions stay at native 24 fps."""
def plan():
    out=[]
    for i in range(1,121):
        t=(i-1)/12
        cam='phone' if i<=18 else ('face' if t<6.3 else 'reach')
        native=1+t*24 if t<7 else 169+(t-7)*36/(119/12-7)
        if i>=97:
            u=(i-96)/24
            f0=169+(95/12-7)*36/(119/12-7)
            m0=36/(119/12-7)/12
            native=(2*u**3-3*u**2+1)*f0+(u**3-2*u**2+u)*24*m0+(-2*u**3+3*u**2)*240+(u**3-u**2)*24*1.9
        native={118:235.,119:237.8,120:240.}.get(i,native)
        out.append(dict(delivery=i,seconds=t,pcm48=(i-1)*4000,camera=cam,native=native))
    return out
