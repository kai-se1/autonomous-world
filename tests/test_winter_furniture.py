import json
import os
import tempfile
import unittest
from pathlib import Path

os.environ['SDL_VIDEODRIVER']='dummy'
os.environ['SDL_AUDIODRIVER']='dummy'

from autonomous_world.sideworld import DECORATIONS, SideWorld


class WinterFurnitureTests(unittest.TestCase):
    def test_cost_placement_and_save_roundtrip(self):
        world=SideWorld()
        world.stock['wood']=9
        for kind in DECORATIONS:
            self.assertTrue(world.place_decoration(kind)[0])
        self.assertEqual(world.stock['wood'],0)
        self.assertEqual(world.comfort(),80)
        self.assertFalse(world.place_decoration('lamp')[0])
        self.assertEqual(world.stock['wood'],0)
        self.assertTrue(all(world.route_room(world.cells()['door'],cell) is not None
                            for cell in world.cells().values()))
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'save.json'
            world.save(path)
            loaded=SideWorld.load(path)
            self.assertEqual(loaded.decorations,world.decorations)
            self.assertEqual(loaded.state(),world.state())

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

    def test_furniture_menu_and_winter_render(self):
        import pygame
        from autonomous_world.sideview import SideApp
        app=SideApp(audio=False)
        try:
            app.command('house')
            app.command('furniture')
            app.world.stock['wood']=9
            app.render()
            self.assertIn('decorate:lamp',app.controls)
            app.command('decorate:lamp')
            self.assertIn('lamp',app.world.decorations)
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