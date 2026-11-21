"""Read-only architectural lens: readable interiors on the continuous world map.

Only projection changes. Collision tiles, AI paths, construction and thermal
state never use this lens. The map cursor uses the exact inverse transform.
"""
class CabinLens:
    def __init__(self,project):
        from .construction import BUILDING_SPECS
        w,h=BUILDING_SPECS[project['kind']]['size']
        self.cx,self.cy=project['origin'][0]+w/2,project['origin'][1]+h/2
        self.rx,self.ry=w/2,h/2
        self.sx,self.sy=16/w,14/h

    def forward(self,pos):
        dx,dy=pos[0]-self.cx,pos[1]-self.cy
        radius=max(abs(dx)/self.rx,abs(dy)/self.ry,1.)
        return self.cx+dx*(1+(self.sx-1)/radius),self.cy+dy*(1+(self.sy-1)/radius)

    def inverse(self,pos):
        dx,dy=pos[0]-self.cx,pos[1]-self.cy
        if abs(dx)<=8 and abs(dy)<=7:
            return self.cx+dx/self.sx,self.cy+dy/self.sy
        low,high=1.,max(abs(dx)/self.rx,abs(dy)/self.ry)+1
        for _ in range(28):
            r=(low+high)/2
            x=dx/(1+(self.sx-1)/r);y=dy/(1+(self.sy-1)/r)
            if max(abs(x)/self.rx,abs(y)/self.ry)>r:low=r
            else:high=r
        r=(low+high)/2
        return self.cx+dx/(1+(self.sx-1)/r),self.cy+dy/(1+(self.sy-1)/r)

    def indoor(self,pos):
        return self.cx-8+pos[0]+.5,self.cy-7+pos[1]+.78
