import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER']='dummy'
os.environ['SDL_AUDIODRIVER']='dummy'

from autonomous_world.sideworld import DECORATIONS, SideWorld


class WinterFurnitureTests(unittest.TestCase):
    def test_cost_placement_and_save_roundtrip(self):
        world=SideWorld()
        world.stock['wood']=sum(item['wood'] for item in DECORATIONS.values())
        for kind in DECORATIONS:
            self.assertTrue(world.place_decoration(kind)[0])
        self.assertEqual(world.stock['wood'],0)
        self.assertEqual(world.comfort(),80)
        self.assertFalse(world.place_decoration('lamp')[0])
        self.assertEqual(world.stock['wood'],0)

        slots=[item['cell'] for item in DECORATIONS.values()]
        self.assertEqual(len(slots),len(set(slots)))
        for x,y in slots:
            self.assertTrue(x==0 or y==0)
            self.assertTrue(0<=x<world.house['width'] and 0<=y<=6)
        self.assertTrue(all(world.route_room(world.cells()['door'],cell) is not None
                            for cell in world.cells().values()))
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'save.json'
            world.save(path)
            loaded=SideWorld.load(path)
            self.assertEqual(loaded.decorations,world.decorations)
            self.assertEqual(loaded.state(),world.state())

    def test_new_furniture_cost_and_comfort(self):
        for kind in ('painting','clock','chest','candle','weaving'):
            with self.subTest(kind=kind):
                world=SideWorld()
                cost=DECORATIONS[kind]['wood']
                world.stock['wood']=cost-1
                self.assertFalse(world.place_decoration(kind)[0])
                self.assertEqual(world.stock['wood'],cost-1)
                self.assertEqual(world.comfort(),50)
                world.stock['wood']=cost+1
                self.assertTrue(world.place_decoration(kind)[0])
                self.assertEqual(world.stock['wood'],1)
                self.assertEqual(world.comfort(),60)

    def test_missing_materials_and_legacy_save(self):
        world=SideWorld()
        self.assertFalse(world.place_decoration('bookshelf')[0])
        self.assertEqual(world.decorations,[])
        state=world.state()
        del state['decorations']
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'old.json'
            path.write_text(json.dumps(state),encoding='utf8')
            restored=SideWorld.load(path)
            self.assertEqual(restored.decorations,[])
            self.assertEqual(restored.comfort(),50)

    def test_rest_comfort_increases_with_furniture(self):
        def rest_gain(decorated):
            world=SideWorld()
            world.decorations=list(DECORATIONS) if decorated else []
            actor=world.agents[0]
            actor.place={'zone':'cabin','cell':list(world.cells()['warm0'])}
            actor.needs['comfort']=50
            world.room_job(actor,'rest','warm0','test')
            world.indoor(actor)
            return actor.needs['comfort']-50
        self.assertGreater(rest_gain(True),rest_gain(False))

    def test_resident_relaxes_near_furniture(self):
        world=SideWorld()
        world.decorations=['lamp']
        actor=world.agents[0]
        actor.place={'zone':'cabin','cell':list(world.cells()['door'])}
        actor.needs.update(hunger=0,fatigue=0)
        actor.committed=100
        world.tick=1
        world.indoor(actor)
        self.assertEqual(actor.action['kind'],'rest')
        self.assertEqual(actor.action['lease'],'lounge0')
        self.assertIsNotNone(world.route_room(actor.place['cell'],world.cells()['lounge0']))

    def test_table_draw_order_follows_the_interpolated_foot(self):
        from autonomous_world.sideview import SideApp

        app = SideApp(audio=False)
        try:
            app.command('house')
            actor = app.world.agents[0]
            actor.place = dict(zone='cabin', cell=[5, 2])
            app.previous_places[actor.id] = dict(zone='cabin', cell=[5, 1])
            with patch.object(app.scene, 'actor') as draw_actor, \
                 patch.object(app.scene, 'draw_room_table') as draw_table:
                order = []
                draw_actor.side_effect = lambda *args: order.append('actor')
                draw_table.side_effect = lambda *args: order.append('table')
                for accumulator, expected in ((0, ['actor', 'table']),
                                              (.24, ['table', 'actor'])):
                    order.clear()
                    app.accumulator = accumulator
                    app.scene.interior(app)
                    self.assertEqual(order, expected)
        finally:
            app.close()

    def test_furniture_menu_and_winter_render(self):
        import pygame
        from autonomous_world.sideview import SideApp
        app=SideApp(audio=False)
        try:
            app.command('house')
            app.command('furniture')
            app.world.stock['wood']=sum(item['wood'] for item in DECORATIONS.values())
            app.render()
            app.command('decorate:lamp')
            self.assertIn('lamp',app.world.decorations)
            for kind in DECORATIONS:
                self.assertIn('decorate:'+kind,app.controls)
                if kind!='lamp':
                    app.command('decorate:'+kind)
            self.assertEqual(set(app.world.decorations),set(DECORATIONS))
            app.render()
            self.assertGreater(pygame.mask.from_threshold(app.canvas,(230,239,232),(1,1,1,255)).count(),0)
            inside=pygame.image.tostring(app.canvas,'RGB')
            app.command('outside')
            app.render()
            self.assertGreater(pygame.mask.from_threshold(app.canvas,(226,236,229),(1,1,1,255)).count(),100)
            outside=pygame.image.tostring(app.canvas,'RGB')
            self.assertNotEqual(inside,outside)
        finally:
            app.close()


if __name__=='__main__':
    unittest.main()
