import argparse
import json
from pathlib import Path
from .model import World
from .simulation import Simulation
from .persistence import save, load


def main():
    parser = argparse.ArgumentParser(description='Autonomous World 自律AI社会シミュレーター')
    parser.add_argument('--seed',type=int,default=42)
    parser.add_argument('--headless',action='store_true')
    parser.add_argument('--ticks',type=int,default=10000)
    parser.add_argument('--load',metavar='FILE')
    parser.add_argument('--save',default='world-save.json')
    parser.add_argument('--log',help='終了時に直近1000イベントをJSONに出力')
    parser.add_argument('--smoke-frames',type=int,default=0,help=argparse.SUPPRESS)
    parser.add_argument('--screenshot',help='終了時の画面をPNGに保存')
    parser.add_argument('--benchmark',help='GUIの測定結果をJSONに出力')
    parser.add_argument('--speed',type=int,choices=(1,5,20),default=1)
    parser.add_argument('--settings',default='display-settings.json',help='ゲーム保存とは別の表示設定JSON')
    parser.add_argument('--classic',action='store_true',help='建築を有効化せずPhase 1を再現（v1保存向け）')
    args = parser.parse_args()
    if args.ticks < 0:
        parser.error('--ticks は0以上です')
    world = load(args.load) if args.load else World(args.seed)
    if not args.classic:
        from .cabin import enable_cabin
        enable_cabin(world)
    if args.headless:
        Simulation(world).step(args.ticks)
        save(world,args.save)
        print(json.dumps(dict(tick=world.tick,agents=len(world.agents),metrics=world.metrics),ensure_ascii=False))
    else:
        from .ui import run
        world = run(world,args.save,args.smoke_frames,args.screenshot,args.benchmark,args.speed,args.settings)
    if args.log:
        Path(args.log).write_text(json.dumps(list(world.events),ensure_ascii=False,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main()
