"""Offline asset build: recorded CC0 piano, original scores, gentle foley edits.

Not run at game startup. The game loads the resulting local WAV files only.
Source samples and their licenses are retained beside the generated assets.
"""
import os,sys,math,wave,json
from array import array
from pathlib import Path
os.environ['SDL_AUDIODRIVER']='dummy'
import pygame

ROOT=Path(__file__).resolve().parents[1]/'assets/audio'
SOURCE=ROOT/'source';RATE=22050

def read(name):
    sample=pygame.mixer.Sound(str(SOURCE/name))
    raw=array('h',sample.get_raw())
    return array('f',((raw[i]+raw[i+1])/65536 for i in range(0,len(raw)-1,2)))

def write(name,data):
    pcm=array('h',(max(-32767,min(32767,round(x*32767))) for x in data))
    with wave.open(str(ROOT/(name+'.wav')),'wb') as out:
        out.setnchannels(1);out.setsampwidth(2);out.setframerate(RATE);out.writeframes(pcm.tobytes())

def loop(data,seconds):
    n=min(len(data),round(seconds*RATE));data=array('f',data[:n]);overlap=min(RATE//4,n//8)
    # Equal-power crossfade across the original recording's seam.
    for i in range(overlap):
        t=i/overlap*math.pi/2
        data[i]=data[n-overlap+i]*math.cos(t)+data[i]*math.sin(t)
    return data[:n-overlap]

def foley(output,source,seconds,gain=1.,smooth_loop=False):
    data=read(source)
    data=loop(data,seconds) if smooth_loop else data[:min(len(data),round(seconds*RATE))]
    if output=='wind':
        low=0.
        for i in range(len(data)):
            low+=(data[i]-low)*.04;data[i]=low
    if not smooth_loop:
        fade=min(len(data)//4,RATE//30)
        for i in range(fade):data[i]*=i/fade;data[-1-i]*=i/fade
    write(output,(x*gain for x in data))

def main():
    pygame.mixer.init(frequency=RATE,size=-16,channels=2)
    notes={note+str(octave):read(f'INSPiano_Vel01_{note}{octave}_01.ogg') for octave in (2,3,4) for note in 'CDEFGAB'}
    scores={
        'morning':(2.5,['E4','G4','D4',None,'A3','B3','G4',None,'E4','D4','C4',None,'G3','D4','E4',None],['C3','A2','F3','G2']),
        'day':(2.0,['G3','D4','E4','G4',None,'A4','E4','D4','G3',None,'B3','D4','A3','E4',None,'G4'],['C3','G2','A2','F3']),
        'evening':(3.0,['A3',None,'E4','D4','G3',None,'C4',None,'E4','G4',None,'D4','B3',None,'C4',None],['F3','C3','G2','C3']),
        'night':(3.8,['E4',None,None,'B3',None,'D4',None,None,'A3',None,'E4',None,None,'G3',None,None],['A2','F3','C3','G2'])}
    for name,(step,melody,bass) in scores.items():
        duration=step*len(melody)+7;mix=array('f',[0])*round(duration*RATE)
        def place(note,at,gain):
            source=notes[note];offset=round(at*RATE)
            for delay,decay in ((0,1),(.19,.13),(.43,.08),(.73,.04)):
                start=offset+round(delay*RATE);size=min(len(source),len(mix)-start)
                for i in range(size):mix[start+i]+=source[i]*gain*decay
        for i,note in enumerate(melody):
            if note:place(note,i*step+.09*(i%3),.38 if name!='night' else .28)
            if i%4==0:place(bass[(i//4)%4],i*step,.25 if name!='night' else .16)
            if name=='day' and i%4==2:place('G3',i*step+.7,.12)
        peak=max(map(abs,mix),default=1);scale=min(1.,.7/max(peak,.001));n=len(mix)
        for i in range(n):mix[i]*=scale*min(1,i/(RATE*2),(n-1-i)/(RATE*5))
        write('bgm-'+name,mix)
    foley('fire','fire.wav',12,.55,True)
    foley('purr','cat_purrsleepy_loop.wav',8,.7,True)
    foley('cat','cat_softmew.wav',2,.5)
    foley('dog','ANMLDog_DogAttention_OS_01.ogg',3,.45)
    foley('simmer','WATRBubl_WaterBubbles_LOOP_01.ogg',8,.35,True)
    foley('wind','WINDVege_LightWindTreesBirds_LOOP_01.ogg',12,.2,True)
    foley('water','WATRLap_WaterLapping_LOOP_01.ogg',10,.25,True)
    foley('rain','RAINInt_ForestCabinRain_LOOP_01.ogg',12,.2,True)
    for surface in ('Grass','Snow','Wood'):
        for take in (1,2):foley(f'step-{surface.lower()}-{take}',f'FEETHmn_Shoe{surface}Walk_OS_0{take}.ogg',.9,.35)
    for action in ('Open','Close'):foley('door-'+action.lower(),f'DOORWood_FrontDoor{action}_OS_01.ogg',1.5,.35)
    for take in (1,2):foley(f'cloth-{take}',f'CLOTHMvmt_ClothingMovement_OS_0{take}.ogg',1.,.35)
    foley('dish','FOODTware_SpoonDrop_OS_01.ogg',.7,.15)
    foley('wood','WOODImpt_LargeWoodDrop_OS_01.ogg',.8,.2)
    foley('chop','WOODImpt_LargeWoodDrop_OS_01.ogg',.2,.12)
    manifest={p.name:dict(bytes=p.stat().st_size) for p in ROOT.glob('*.wav')}
    (ROOT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    print('Built',len(manifest),'original-score / edited-recording WAV assets',flush=True)
    pygame.mixer.quit()

if __name__=='__main__':main()
