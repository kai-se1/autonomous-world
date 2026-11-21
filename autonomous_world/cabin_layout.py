"""Small open-plan cabin. Coordinates describe feet, not decoration pixels."""
from collections import deque

WIDTH,HEIGHT=16,14
DOOR=(8,12)
COOK=(12,4)
SEATS=tuple((x,y) for y in (5,7) for x in (6,7,8,9,10))
BEDS=tuple((x,y) for x in (2,14) for y in (4,6,8,10,12))
BLOCKED={(x,6) for x in range(6,11)}|{(x,3) for x in range(11,14)}


def path(start,goal,occupied=()):
    start,goal=tuple(start),tuple(goal)
    forbidden=BLOCKED|set(map(tuple,occupied))
    queue=deque([start]);seen={start:None}
    while queue:
        p=queue.popleft()
        if p==goal:
            result=[]
            while seen[p] is not None:
                result.append(list(p));p=seen[p]
            return result[::-1]
        x,y=p
        for n in ((x-1,y),(x,y-1),(x+1,y),(x,y+1)):
            if 1<=n[0]<=14 and 3<=n[1]<=12 and n not in forbidden and n not in seen:
                seen[n]=p;queue.append(n)
    return None
