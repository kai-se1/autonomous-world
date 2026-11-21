"""One clock for life, daylight, UI and music; fixed tick, not wall time."""
import math

PERIODS=(('morning',6,10,'朝'),('day',10,18,'昼'),('evening',18,22,'夕方'))

def hour(world):
    return (16+world.tick/100)%24

def period(world):
    h=hour(world)
    return next((key for key,start,end,_ in PERIODS if start<=h<end),'night')

def label(world):
    return dict(morning='朝',day='昼',evening='夕方',night='夜')[period(world)]

def darkness(world):
    # Smooth dawn/dusk; never obscure the outdoor residents.
    light=(1+math.cos((hour(world)-13)*math.pi/12))/2
    return round(38*(1-light))
