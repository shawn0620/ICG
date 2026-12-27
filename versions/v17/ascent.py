"""Camera for the climb. The incoming clock includes the original preroll."""
from math import sin, pi
from pace import to51
from night import V, aim, blend, smooth


START, END = to51(26.83)+3., to51(29.39)+3.


def windows(g):
    # Real recessed bays and sill lighting. Close columns travel faster
    # than the intersection and towers as the camera rises between them.
    def box(x,y,z,w,h,d,color,kind=109):
        g.geom('block',V(x,y,z),V(w,h,d),color,kind)
    x = -5.37
    box(x-.297,4.93,.09,.262,4.93,3.49,'191d39')
    for k in range(7):
        z = -3.29+1.12*k
        box(x+.045,4.93,z,.054,4.93,.043,'565372')
        if k==6:
            continue
        for j in range(8):
            y = 1.13+j*1.094
            color = ('1c2846','3a73a0','3266a2','171f43','755674')[(k*13+j*7)%5]
            box(x,y,z+.56,.027,.397,.502,color,108)
            if (k*13+j*7)%5 in (1,2,4):
                box(x+.031,y+.31,z+.56,.019,.022,.384,'9ebdff',108)
            box(x+.039,y-.17,z+.56,.029,.019,.512,'242a46')
    for j in range(9):
        y=.592+j*1.094
        box(x+.083,y,.066,.126,.076,3.41,'455476')
        box(x+.215,y+.016,.066,.011,.012,3.41,'3592ca',108)


def shot(g,t,b,r,m,joint,small,rig):
    if not START<=t<END:
        return rig
    face=joint['face']
    if t<2373/60:
        u=smooth(START,2373/60,t)
        eye,at,lens,bank,focal,iris=rig
        return eye+V(-.31*u,.65*u,-.26*u),blend(at,small,.51*u),lens,bank-.061*u,focal,iris
    # Leave the facade on the existing angle change, never mid-shot.
    if t<2479/60:
        windows(g)
    if t<2421/60:
        # Climb above the projectile and look back at the receding road.
        u=(t-2373/60)/.8
        focus=blend(small,face,.214+.121*u)
        return aim(focus,V(-1.61+3.4*u,3.24+4.14*u,4.12-1.71*u),47.3,-.19+.36*u)
    if t<2479/60:
        # Reverse the sight line as the giant springs from street level.
        u=(t-2421/60)/(58/60)
        focus=blend(small,face,.39-.08*u)+V(0,-.44,0)
        return aim(focus,V(-3.06+1.24*u,-2.62+2.49*u,7.23-.84*u),52.,-.106+.17*u)
    # Ride alongside blue through the gap, then overtake and turn toward
    # the punching hand. The original impact framing takes over at the end.
    u=smooth(2479/60,42.126,t)
    target=blend(b,face,.207+.282*u)+V(0,.32*(1-u),0)
    offset=V(-1.92+3.07*u,1.01-2.05*u,4.83+1.43*u)
    approach=aim(target,offset,50.-7.*u,.163-.28*sin(pi*u))
    f=smooth(41.896,42.24,t)
    return tuple(blend(a,b,f) for a,b in zip(approach,rig))
